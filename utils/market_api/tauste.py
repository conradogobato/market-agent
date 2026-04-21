import json
import requests

class TausteApi:
    base_url = "https://commerce.adobe.io/search/graphql"
    
    @staticmethod
    def get_region(zip_code:str) -> list:
      url = "https://tauste.com.br/branchredirect/set"
      data = {
          "zipcode": zip_code,
          "current_url": "https://tauste.com.br/",
          "current_store_code": ""
      }
      response = requests.post(
          url,
          data=data,
      )
      res = response.json()
      code = res.get("code", None)
      if not code:
          raise ValueError("Invalid zip code or region not found.")
      return code
    
    @staticmethod
    def search_products(term:str, region_id:str) -> list:
        try:
          url = TausteApi.base_url
          headers = {
            "Accept": "*/*",
            "Origin": "https://tauste.com.br",
            "Referer": "https://tauste.com.br/",
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Safari/605.1.15",
            "X-Api-Key": "search_gql",
            "Magento-Environment-Id": "223bc94d-7a29-4095-b489-9d3572a1cfb8",
            "Magento-Store-View-Code": region_id,
            "Magento-Store-Code": f"{region_id}_store",
            "Magento-Website-Code": f"{region_id}_website",

            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Accept-Language": "pt-BR,pt;q=0.9",
            "Accept-Encoding": "gzip, deflate",
          }
          query = """
          query productSearch {
            productSearch(phrase: "%s", filter: {eq: "1", attribute: "inStock"}) {
              total_count
              items {
                product {
                  sku
                  name
                  uid
                  price_range { minimum_price { final_price { currency value } } }
                  canonical_url
                  thumbnail { url }
                }
              }
              page_info { current_page page_size total_pages total_pages }
            }
          }
          """ % term

          payload = {"query": query}
          body = json.dumps(payload, ensure_ascii=False)

          r = requests.post(url, data=body.encode("utf-8"), headers=headers, timeout=30)
          r.raise_for_status()
          data = r.json()
          products_db = []
          for item in data["data"]["productSearch"]["items"]:
              product = item["product"]
              product_object = {
                  "name": product["name"],
                  "price": product["price_range"]["minimum_price"]["final_price"]["value"],
                  "market": "Tauste"
              }
              products_db.append(product_object)
          return products_db
        except Exception as e:
          raise Exception(f"Error searching products: {e}")
       


