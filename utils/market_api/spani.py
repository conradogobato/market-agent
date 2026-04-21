import os
import requests

class SpaniApi:
    base_url = "https://services-beta.vipcommerce.com.br/api-admin/v1/"
    @staticmethod
    def _headers() -> dict[str, str]:
        token = os.getenv("SPANI_BEARER_TOKEN")
        if not token:
            raise ValueError("Missing SPANI_BEARER_TOKEN env var.")
        return {
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
            "DomainKey": "spanionline.com.br",
            "Origin": "https://www.spanionline.com.br",
            "Referer": "https://www.spanionline.com.br/",
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Safari/605.1.15",
            "OrganizationId": "67",
            "Accept-Language": "pt-BR,pt;q=0.9",
            "Content-Type": "application/json",
        }

    @staticmethod
    def search_products(term: str) -> list:
        url = f"{SpaniApi.base_url}org/67/filial/1/centro_distribuicao/6/loja/buscas/produtos/termo/{term}"
        r = requests.get(url, headers=SpaniApi._headers(), timeout=30)
        r.raise_for_status()
        data = r.json()
        products_db = []
        for product in data["data"]["produtos"]:
            product_object = {
                "name": product["descricao"],
                "price": product["preco"],
                "market": "Spani"
            }
            products_db.append(product_object)
        return products_db
    
