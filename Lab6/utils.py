import json
import os
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
EMBEDDING_MODEL = "openai/text-embedding-3-small"
RERANK_MODEL = "cohere/rerank-4-pro"
MIN_SIMILARITY_SCORE = 0.2694
MIN_RERANK_SCORE = 0.6


def _api_headers() -> dict[str, str]:
    if not OPENROUTER_API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY environment variable is not set.")

    return {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }


def dotProduct(vecA: list[float], vecB: list[float]) -> float:
    return sum(a * b for a, b in zip(vecA, vecB))


def serializeProduct(product: dict[str, Any]) -> str:
    fields = [
        str(product.get("title", "")),
        str(product.get("description", "")),
        str(product.get("category", "")),
    ]
    brand = product.get("brand")
    if brand:
        fields.append(str(brand))
    return ". ".join(field.strip() for field in fields if field.strip())


def loadDatabase(
    products_path: Path | str = BASE_DIR / "products.json",
    vectors_path: Path | str = BASE_DIR / "vectors.tsv",
) -> list[dict[str, Any]]:
    products_file = Path(products_path)
    vectors_file = Path(vectors_path)

    with products_file.open("r", encoding="utf-8") as file:
        products = json.load(file)
    if not isinstance(products, list):
        raise ValueError(f"{products_file} must contain a JSON array.")

    vectors: list[list[float]] = []
    with vectors_file.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            line = line.rstrip("\r\n")
            if not line:
                continue
            try:
                vectors.append([float(value) for value in line.split("\t")])
            except ValueError as error:
                raise ValueError(
                    f"Invalid vector value on line {line_number} of {vectors_file}."
                ) from error

    if len(products) != len(vectors):
        raise ValueError(
            f"Product/vector count mismatch: {len(products)} products and "
            f"{len(vectors)} vectors."
        )

    for product, vector in zip(products, vectors):
        if not isinstance(product, dict):
            raise ValueError("Every product in products.json must be an object.")
        product["embedding"] = vector
    return products


def embed_texts(texts: list[str]) -> list[list[float]]:
    response = requests.post(
        f"{OPENROUTER_BASE_URL}/embeddings",
        headers=_api_headers(),
        json={"model": EMBEDDING_MODEL, "input": texts},
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()["data"]
    if len(data) != len(texts):
        raise ValueError(
            f"Embedding response count mismatch: received {len(data)} vectors "
            f"for {len(texts)} inputs."
        )
    ordered_data = sorted(data, key=lambda item: int(item["index"]))
    return [
        [float(value) for value in item["embedding"]]
        for item in ordered_data
    ]


def embed_query(query: str) -> list[float]:
    return embed_texts([query])[0]


def rerankResults(
    query: str,
    products: list[dict[str, Any]],
    topN: int = 5,
) -> list[dict[str, Any]]:
    documents = [serializeProduct(product) for product in products]
    response = requests.post(
        f"{OPENROUTER_BASE_URL}/rerank",
        headers=_api_headers(),
        json={
            "model": RERANK_MODEL,
            "query": query,
            "documents": documents,
            "top_n": topN,
        },
        timeout=60,
    )
    response.raise_for_status()
    results = response.json()["results"]

    reranked: list[dict[str, Any]] = []
    for result in results:
        index = int(result["index"])
        if not 0 <= index < len(products):
            raise ValueError(f"Rerank response contains invalid document index {index}.")
        product = dict(products[index])
        product["rerank_score"] = float(result["relevance_score"])
        reranked.append(product)
    return reranked


def searchProducts(
    query: str,
    products: list[dict[str, Any]],
    minScore: float = MIN_SIMILARITY_SCORE,
) -> list[dict[str, Any]]:
    query_embedding = embed_query(query)
    candidates: list[dict[str, Any]] = []
    nearest_products: list[dict[str, Any]] = []
    for product in products:
        vector_score = dotProduct(query_embedding, product["embedding"])
        candidate = dict(product)
        candidate["vector_score"] = vector_score
        nearest_products.append(candidate)
        if vector_score >= minScore:
            candidates.append(candidate)

    if not candidates:
        candidates = nearest_products

    candidates.sort(key=lambda product: product["vector_score"], reverse=True)
    candidates = candidates[:20]
    if not candidates:
        return []
    reranked = rerankResults(query, candidates, topN=5)
    return [
        product
        for product in reranked
        if product["rerank_score"] >= MIN_RERANK_SCORE
    ][:5]
