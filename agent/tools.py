import os
import requests
from utils.db import get_conn
from langchain_core.messages import HumanMessage, SystemMessage
from langchain.tools import tool
from langchain.chat_models import init_chat_model
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
load_dotenv()

@tool
def get_product_from_db(product: str) -> dict:
    """Tool usada para pegar os dados dos produtos com base no que o usuário pediu.
    Consulta feita no banco de dados.

    Entrada:
        produto: str produto a ser consultado
    Saída:
        chosen: {} produto computado na função
    """
    endpoint = os.getenv("EMBED_ENDPOINT", "http://localhost:8001/embed")
    resp = requests.post(endpoint, json={"texts": [product]}, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    emb = data.get("embedding")
    
    conn = get_conn()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(f"""SELECT * FROM products_pgvector
        ORDER BY embedding <=> '{emb[0]}'
        LIMIT 5;""")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    names = [row["name"] for row in rows]

    llm_avaliadora = init_chat_model("gpt-4o-mini")
    choice = llm_avaliadora.invoke([
        SystemMessage(
            content="Escolha EXATAMENTE 1 item da lista que seja o mais parecido com o produto pedido. Responda apenas com o texto exato do item escolhido. Caso nenhum item seja parecido, retorne None."
        ),
        HumanMessage(content=f"Produto pedido: {product}\nLista: {names}")
    ]).content.strip()

    pick = {"name": c["name"], "price": float(c["price"]), "market": c["market"]} if (c := next((c for c in rows if c["name"] == choice), None)) else {"name": product, "price": None, "market": None}
    return pick