import os
import sys
from decimal import Decimal
from pathlib import Path

import requests
from psycopg2.extras import execute_values
from dotenv import load_dotenv


project_root = Path(__file__).resolve().parents[2]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from atacadao import AtacadaoApi
from spani import SpaniApi
from tauste import TausteApi
from utils.db import get_conn, _required_env

load_dotenv()


def _required_int_env(name: str) -> int:
    raw = _required_env(name)
    try:
        return int(raw)
    except ValueError as e:
        raise ValueError(f"Invalid int env var {name}={raw!r}") from e



def ensure_products_table(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id BIGSERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                price NUMERIC(10, 2) NOT NULL,
                market TEXT NOT NULL,
                collected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                UNIQUE (name, market)
            );
            """
        )
    conn.commit()

def ensure_products_pgvector_table(conn, embed_dim: int) -> None:
    with conn.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        cur.execute(
            f"""
            CREATE TABLE IF NOT EXISTS products_pgvector (
                id BIGSERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                price NUMERIC(10, 2) NOT NULL,
                market TEXT NOT NULL,
                collected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                embedding vector({int(embed_dim)}) NOT NULL,
                UNIQUE (name, market)
            );
            """
        )
    conn.commit()


def _vector_literal(values: list[float]) -> str:
    return "[" + ",".join(f"{float(v):.10g}" for v in values) + "]"


def embed_texts(texts: list[str]) -> list[list[float]]:
    endpoint = os.getenv("EMBED_ENDPOINT", "http://localhost:8001/embed")
    resp = requests.post(endpoint, json={"texts": texts}, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    emb = data.get("embedding")
    if emb is None:
        raise ValueError("Embedder response missing 'embedding'")

    if isinstance(emb, list) and emb and isinstance(emb[0], (int, float)):
        return [list(map(float, emb))]

    if not isinstance(emb, list):
        raise ValueError(f"Unexpected embedding type: {type(emb)!r}")

    out: list[list[float]] = []
    for row in emb:
        if not isinstance(row, list):
            raise ValueError("Unexpected embedding row type")
        out.append([float(x) for x in row])
    return out


def upsert_products(conn, products: list[dict]) -> int:
    rows: list[tuple[str, Decimal, str]] = []
    for product in products:
        name = product.get("name")
        market = product.get("market")
        price = product.get("price")
        if not name or not market or price is None:
            continue
        rows.append((str(name), Decimal(str(price)), str(market)))

    if not rows:
        return 0

    with conn.cursor() as cur:
        execute_values(
            cur,
            """
            INSERT INTO products (name, price, market)
            VALUES %s
            ON CONFLICT (name, market)
            DO UPDATE SET
                price = EXCLUDED.price,
                collected_at = NOW();
            """,
            rows,
        )
    conn.commit()
    return len(rows)


def upsert_products_pgvector(conn, products: list[dict]) -> int:
    embed_dim = _required_int_env("EMBED_DIM")

    rows: list[tuple[str, Decimal, str]] = []
    texts: list[str] = []
    for product in products:
        name = product.get("name")
        market = product.get("market")
        price = product.get("price")
        if not name or not market or price is None:
            continue
        name = str(name)
        market = str(market)
        rows.append((name, Decimal(str(price)), market))
        texts.append(name)

    if not rows:
        return 0

    embeddings = embed_texts(texts)
    if len(embeddings) != len(rows):
        raise ValueError(
            f"Embedder returned {len(embeddings)} embeddings for {len(rows)} texts"
        )
    if embeddings and len(embeddings[0]) != embed_dim:
        raise ValueError(
            f"Embedding dim mismatch: got {len(embeddings[0])}, expected {embed_dim}. "
            "Ajuste EMBED_DIM no .env."
        )

    ensure_products_pgvector_table(conn, embed_dim=embed_dim)

    pg_rows: list[tuple[str, Decimal, str, str]] = []
    for (name, price, market), emb in zip(rows, embeddings, strict=True):
        pg_rows.append((name, price, market, _vector_literal(emb)))

    with conn.cursor() as cur:
        execute_values(
            cur,
            """
            INSERT INTO products_pgvector (name, price, market, embedding)
            VALUES %s
            ON CONFLICT (name, market)
            DO UPDATE SET
                price = EXCLUDED.price,
                collected_at = NOW(),
                embedding = EXCLUDED.embedding;
            """,
            pg_rows,
        )
    conn.commit()
    return len(pg_rows)


def collect_products(term: str, zip_code: str) -> list[dict]:
    tauste_region = TausteApi.get_region(zip_code)
    tauste_products = TausteApi.search_products(term, tauste_region)

    try:
        spani_products = SpaniApi.search_products(term)
    except ValueError as e:
        print(f"[collect] Skipping Spani: {e}")
        spani_products = []

    atacadao_region = AtacadaoApi.get_region(zip_code)
    atacadao_products = AtacadaoApi.search_products(term, atacadao_region)

    return [*tauste_products, *spani_products, *atacadao_products]


def main() -> int:
    products = collect_products("ovos", "12244615")
    for product in products:
        print(product)

    conn = get_conn()
    try:
        ensure_products_table(conn)
        inserted = upsert_products(conn, products)
        print(f"Persistidos (insert/update): {inserted}")

        if os.getenv("EMBED_DIM"):
            inserted_vec = upsert_products_pgvector(conn, products)
            print(f"Persistidos (pgvector): {inserted_vec}")
        else:
            print("Pulando pgvector: defina EMBED_DIM para ativar.")
    finally:
        conn.close()

    return 0




if __name__ == "__main__":
    raise SystemExit(main())
