import requests
class AtacadaoApi:
    base_url = "https://www.atacadao.com.br/api/"    
    headers = {
            "Accept": "*/*",
            "Accept-Language": "pt-BR,pt;q=0.9",
            "Accept-Encoding": "gzip, deflate",  
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Safari/605.1.15",
            "Referer": "https://www.atacadao.com.br/s?q=cerveja&sort=score_desc&page=0",
            "Connection": "keep-alive",
        }

    @staticmethod
    def get_region(zip_code:str) -> str:
        url = f"{AtacadaoApi.base_url}checkout/pub/regions?postalCode={zip_code}&sc=2&country=BR"
        r = requests.get(url, headers=AtacadaoApi.headers, timeout=30)
        r.raise_for_status()
        data = r.json()
        return data[0]["id"]
    
    @staticmethod
    def search_products(term:str, region_id:str) -> list:
        url = f"{AtacadaoApi.base_url}graphql"
        params = {
            "operationName": "SearchSuggestionsQuery",
            "variables": r'{"term":"%s","selectedFacets":[{"key":"channel","value":"{\"salesChannel\":\"1\",\"regionId\":\"%s\",\"seller\":\"atacadaobr60\"}"},{"key":"locale","value":"pt-BR"}]}' % (term, region_id)
        }
        r = requests.get(url, params=params, headers=AtacadaoApi.headers, timeout=30)
        r.raise_for_status()
        data = r.json()
        products_db = []
        for product in data["data"]["search"]["suggestions"]["products"]:
            product_object = {
                "name": product["name"],
                "price": product["offers"]["highPrice"],
                "market": "Atacadão"
            }
            products_db.append(product_object)
        return products_db