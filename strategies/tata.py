import json
from typing import Optional

import requests

from product_lookup import ProductInfo, ProductLookupStrategy

# Tata usa VTEX FastStore con GraphQL. La búsqueda web renderiza en el cliente
# via React, por lo que scraping HTML no funciona. En cambio, el frontend llama
# a /api/graphql con una persisted query (identificada solo por operationName).
#
# Importante: NO mandamos channel/regionId aunque la web sí lo hace. Esa facet
# filtra disponibilidad por sucursal (Maldonado, Montevideo, etc) y nos limita
# entre 16% y 25% del catálogo. Para lookup por EAN queremos el catálogo
# completo, sin importar dónde haya stock.

_GQL_URL = "https://www.tata.com.uy/api/graphql"

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
}


class TataStrategy(ProductLookupStrategy):
    def lookup(self, ean: str) -> Optional[ProductInfo]:
        variables = {
            "first": 1,
            "after": "0",
            "sort": "score_desc",
            "term": ean,
            "selectedFacets": [],
        }
        params = {
            "operationName": "ProductsQuery",
            "variables": json.dumps(variables, separators=(",", ":")),
        }
        headers = {
            **_HEADERS,
            "Referer": f"https://www.tata.com.uy/s/?q={ean}&sort=score_desc",
        }

        response = requests.get(_GQL_URL, params=params, headers=headers, timeout=self.timeout)
        response.raise_for_status()

        edges = (
            response.json()
            .get("data", {})
            .get("search", {})
            .get("products", {})
            .get("edges", [])
        )
        if not edges:
            return None

        node = edges[0]["node"]
        name = node.get("name", "")
        brand = node.get("brand", {}).get("brandName", "")
        images = node.get("image", [])
        image_url = images[0].get("url", "") if images else ""

        # Tata (FastStore) no expone description ni nombres de categoría —
        # solo categoriesIds. Quedan vacíos.
        return ProductInfo(
            name=name,
            brand=brand,
            image_url=image_url,
            store="Tata",
        )
