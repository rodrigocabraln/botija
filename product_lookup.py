import importlib
import json
import os
import sys
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv

from image import url_to_webp_base64

load_dotenv()

# Registro de estrategias disponibles: nombre → módulo.Clase
_REGISTRY: dict[str, str] = {
    "tata":      "strategies.tata.TataStrategy",
    "eldorado":  "strategies.eldorado.ElDoradoStrategy",
    "dia":       "strategies.dia.DiaStrategy",
    "jumbo":     "strategies.jumbo.JumboStrategy",
    "carrefour": "strategies.carrefour.CarrefourStrategy",
    "masonline": "strategies.masonline.MasOnlineStrategy",
    "vea":       "strategies.vea.VeaStrategy",
    "discoar":   "strategies.discoar.DiscoARStrategy",
}


@dataclass
class ProductInfo:
    # Mergeables: si una estrategia los devuelve vacíos, la siguiente puede completarlos.
    name: str = ""
    brand: str = ""
    image_url: str = ""
    # Del primer match. No se completan desde estrategias posteriores.
    category: str = ""
    store: str = ""
    description: str = ""

    _MERGEABLE = ("name", "brand", "image_url")

    def is_complete(self) -> bool:
        return all(getattr(self, f) for f in self._MERGEABLE)

    def merge(self, other: "ProductInfo") -> "ProductInfo":
        """Solo combina los mergeables. Los demás se preservan del self."""
        return ProductInfo(
            **{f: getattr(self, f) or getattr(other, f) for f in self._MERGEABLE},
        )


class ProductLookupStrategy(ABC):
    test_ean: str = "8445291738775"
    timeout: float = float(os.getenv("STRATEGY_TIMEOUT", "5"))

    @abstractmethod
    def lookup(self, ean: str) -> Optional[ProductInfo]:
        pass


def _load_strategy(name: str) -> ProductLookupStrategy:
    path = _REGISTRY.get(name.strip().lower())
    if not path:
        raise ValueError(f"Estrategia desconocida: '{name}'. Disponibles: {list(_REGISTRY)}")
    module_path, class_name = path.rsplit(".", 1)
    module = importlib.import_module(module_path)
    return getattr(module, class_name)()


def _strategies_from_env() -> list[ProductLookupStrategy]:
    order = os.getenv("STRATEGIES", "")
    if not order:
        raise RuntimeError("STRATEGIES no definido en .env")
    return [_load_strategy(name) for name in order.split(",") if name.strip()]


class ProductLookup:
    def __init__(self, strategies: list[ProductLookupStrategy]):
        self.strategies = strategies

    def lookup(self, ean: str) -> Optional[ProductInfo]:
        merged = ProductInfo()
        primary: Optional[ProductInfo] = None

        for strategy in self.strategies:
            if merged.is_complete():
                break
            try:
                partial = strategy.lookup(ean)
                if partial:
                    if primary is None:
                        primary = partial
                    merged = merged.merge(partial)
            except Exception as e:
                print(f"  [{strategy.__class__.__name__}] error: {e}")

        if not merged.name:
            return None

        return ProductInfo(
            name=merged.name,
            brand=merged.brand,
            image_url=merged.image_url,
            category=primary.category,
            store=primary.store,
            description=primary.description,
        )


def run_tests() -> None:
    counts = {"match": 0, "not_found": 0, "error": 0}
    col_name = max(len(k) for k in _REGISTRY) + 2

    print(f"{'Estrategia':{col_name}} {'Estado':<12} {'Tiempo':>7}  Detalle")
    print("-" * 80)

    for key in _REGISTRY:
        strategy = _load_strategy(key)
        ean = strategy.test_ean
        t0 = time.time()
        try:
            result = strategy.lookup(ean)
            elapsed = time.time() - t0
            if result and result.name:
                status = "✓ match"
                detail = f"{result.name[:45]}  |  {result.brand}"
                counts["match"] += 1
            else:
                status = "~ not found"
                detail = f"EAN {ean}"
                counts["not_found"] += 1
        except Exception as e:
            elapsed = time.time() - t0
            status = "✗ error"
            detail = str(e)[:70]
            counts["error"] += 1

        print(f"{key:{col_name}} {status:<12} {elapsed:>6.1f}s  {detail}")

    print("-" * 80)
    print(
        f"Total: {counts['match']} match  "
        f"{counts['not_found']} not found  "
        f"{counts['error']} error"
    )


def to_response(ean: str, result: ProductInfo) -> dict:
    """Construye la respuesta uniforme usada por la API y el CLI."""
    return {
        "ean": ean,
        "name": result.name,
        "brand": result.brand,
        "category": result.category,
        "store": result.store,
        "description": result.description,
        "image_base64": url_to_webp_base64(result.image_url),
    }


def main() -> None:
    print("Código EAN: ", end="", file=sys.stderr, flush=True)
    ean = input().strip()
    if not ean:
        print("EAN vacío.", file=sys.stderr)
        return

    strategies = _strategies_from_env()
    lookup = ProductLookup(strategies)
    result = lookup.lookup(ean)

    if result is None:
        print("Producto no encontrado.", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(to_response(ean, result), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        run_tests()
    else:
        main()
