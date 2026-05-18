from typing import Optional

import requests

from product_lookup import ProductInfo, ProductLookupStrategy

# El Dorado usa VTEX IO clásico. El endpoint de Intelligent Search devuelve
# JSON directamente sin necesidad de ejecutar JavaScript.
_SEARCH_URL = (
    "https://www.eldorado.com.uy/api/io/_v/api/intelligent-search/product_search"
)

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}


class ElDoradoStrategy(ProductLookupStrategy):
    def lookup(self, ean: str) -> Optional[ProductInfo]:
        params = {"query": ean, "count": 1, "locale": "es-UY"}
        response = requests.get(
            _SEARCH_URL, params=params, headers=_HEADERS, timeout=self.timeout
        )
        response.raise_for_status()

        products = response.json().get("products", [])
        if not products:
            return None

        p = products[0]
        items = p.get("items", [])
        if not items or items[0].get("ean") != ean:
            return None

        name = p.get("productName", "")
        brand = p.get("brand", "")
        image_url = (
            items[0]["images"][0]["imageUrl"]
            if items[0].get("images")
            else ""
        )
        categories = p.get("categories", [])
        category = categories[0].strip("/") if categories else ""
        description = p.get("description", "")

        return ProductInfo(
            name=name,
            brand=brand,
            image_url=image_url,
            category=category,
            store="El Dorado",
            description=description,
        )
