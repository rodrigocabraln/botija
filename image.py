"""Descarga la imagen del producto desde el CDN del super y la re-encodea
como WebP base64. Así la respuesta de la API es autocontenida y no depende
del CDN del super para los consumidores finales."""

import base64
from io import BytesIO
from typing import Optional

import requests
from PIL import Image

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
}


def url_to_webp_base64(url: str, quality: int = 85) -> Optional[str]:
    """Devuelve la imagen como base64 WebP, o None si falla la descarga/conversión."""
    if not url:
        return None
    try:
        response = requests.get(url, headers=_HEADERS, timeout=10)
        response.raise_for_status()

        img = Image.open(BytesIO(response.content))
        # WebP soporta RGB y RGBA. Cualquier otro modo (P, CMYK, L, etc) se convierte.
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")

        buf = BytesIO()
        img.save(buf, format="WebP", quality=quality, method=6)
        return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return None
