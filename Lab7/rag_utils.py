import json
import os
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import chromadb
from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction
from dotenv import load_dotenv

COLLECTION_NAME = "node-docs"
EMBEDDING_MODEL = "openai/text-embedding-3-small"
RERANK_URL = "https://openrouter.ai/api/v1/rerank"
RERANK_MODEL = "cohere/rerank-v3.5"


def create_embedding_function() -> OpenAIEmbeddingFunction:
    return OpenAIEmbeddingFunction(
        api_key=get_openrouter_api_key(),
        model_name=EMBEDDING_MODEL,
        api_base="https://openrouter.ai/api/v1",
    )


def get_chroma_client() -> chromadb.ClientAPI:
    return chromadb.HttpClient(host="localhost", port=8000)


def get_chroma_collection() -> chromadb.Collection:
    return get_chroma_client().get_collection(
        name=COLLECTION_NAME,
        embedding_function=create_embedding_function(),
    )


def get_openrouter_api_key() -> str:
    load_dotenv(Path(__file__).resolve().with_name(".env"))
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is missing. Set it in the Lab7 .env file or environment."
        )
    return api_key


def retrieve_candidates(question: str, limit: int = 25) -> list[dict[str, Any]]:
    collection = get_chroma_collection()
    result = collection.query(
        query_texts=[question],
        n_results=limit,
        include=["documents", "metadatas"],
    )

    ids = result["ids"][0]
    documents = result["documents"][0]
    metadatas = result["metadatas"][0]
    return [
        {
            "id": chunk_id,
            "content": content,
            "metadata": metadata or {},
        }
        for chunk_id, content, metadata in zip(ids, documents, metadatas)
        if content is not None
    ]


def rerank_candidates(
    question: str,
    candidates: list[dict[str, Any]],
    top_n: int,
) -> list[dict[str, Any]]:
    if not candidates:
        return []
    if top_n < 1:
        raise ValueError("top_n must be at least 1")

    payload = json.dumps(
        {
            "model": RERANK_MODEL,
            "query": question,
            "documents": [candidate["content"] for candidate in candidates],
            "top_n": min(top_n, len(candidates)),
        }
    ).encode("utf-8")
    request = Request(
        RERANK_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {get_openrouter_api_key()}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=60) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"OpenRouter rerank request failed ({error.code}): {details}"
        ) from error

    results = response_data.get("results") if isinstance(response_data, dict) else None
    if not isinstance(results, list):
        raise RuntimeError("OpenRouter rerank response did not contain a results list.")

    ranked: list[dict[str, Any]] = []
    for result in results[:top_n]:
        if not isinstance(result, dict):
            raise RuntimeError("OpenRouter rerank response contained an invalid result.")
        index = result.get("index")
        score = result.get("relevance_score")
        if (
            isinstance(index, bool)
            or not isinstance(index, int)
            or index < 0
            or index >= len(candidates)
            or isinstance(score, bool)
            or not isinstance(score, (int, float))
        ):
            raise RuntimeError("OpenRouter rerank response contained an invalid result.")

        ranked_candidate = dict(candidates[index])
        ranked_candidate["relevance_score"] = float(score)
        ranked.append(ranked_candidate)
    return ranked
