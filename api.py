import os

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, status

from product_lookup import ProductLookup, _strategies_from_env, to_response

load_dotenv()

_API_TOKEN = os.getenv("API_TOKEN")
if not _API_TOKEN:
    raise RuntimeError("API_TOKEN no definido en .env")

app = FastAPI(
    title="botija",
    description="Buscame el código, botija — lookup de productos por EAN en supermercados de UY y AR.",
    version="1.0.0",
)

_lookup = ProductLookup(_strategies_from_env())


def _verify_token(authorization: str = Header(None)) -> None:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Falta header Authorization: Bearer <token>",
        )
    if authorization[len("Bearer "):] != _API_TOKEN:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
        )


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/product/{ean}", dependencies=[Depends(_verify_token)])
def get_product(ean: str) -> dict:
    result = _lookup.lookup(ean)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Producto no encontrado para EAN {ean}",
        )
    return to_response(ean, result)
