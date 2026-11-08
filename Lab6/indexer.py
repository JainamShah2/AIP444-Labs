import json
import re
from pathlib import Path
from typing import Any

import requests

from utils import BASE_DIR, embed_texts, serializeProduct


PRODUCTS_URL = "https://dummyjson.com/products?limit=200"


def _sanitize_metadata(value: Any) -> str:
    return re.sub(r"[\t\r\n]", "", str(value or ""))


def index_products() -> None:
    response = requests.get(PRODUCTS_URL, timeout=30)
    response.raise_for_status()
    products = response.json()["products"]
    if not isinstance(products, list):
        raise ValueError("Product API response must contain a products array.")

    products_path = BASE_DIR / "products.json"
    vectors_path = BASE_DIR / "vectors.tsv"
    metadata_path = BASE_DIR / "metadata.tsv"

    products_path.write_text(
        json.dumps(products, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    embeddings = embed_texts([serializeProduct(product) for product in products])
    if len(embeddings) != len(products):
        raise ValueError(
            f"Product/embedding count mismatch: {len(products)} products and "
            f"{len(embeddings)} vectors."
        )

    vectors_path.write_text(
        "".join("\t".join(map(str, vector)) + "\n" for vector in embeddings),
        encoding="utf-8",
    )

    metadata_lines = ["Title\tCategory\n"]
    metadata_lines.extend(
        f"{_sanitize_metadata(product.get('title', ''))}\t"
        f"{_sanitize_metadata(product.get('category', ''))}\n"
        for product in products
    )
    metadata_path.write_text("".join(metadata_lines), encoding="utf-8")
    print(f"Indexed {len(products)} products in {BASE_DIR}.")


if __name__ == "__main__":
    index_products()
