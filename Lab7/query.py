import argparse
from typing import Any

from rag_utils import rerank_candidates, retrieve_candidates


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Retrieve and rerank Node.js documentation chunks."
    )
    parser.add_argument("query", nargs="+", help="Search query")
    args = parser.parse_args()
    question = " ".join(args.query)

    candidates = retrieve_candidates(question, limit=25)
    ranked: list[dict[str, Any]] = rerank_candidates(
        question,
        candidates,
        top_n=5,
    )
    if not ranked:
        print("No matching documentation chunks found.")
        return

    for position, result in enumerate(ranked, start=1):
        metadata = result["metadata"]
        print(
            f"{position}. {metadata.get('source', 'unknown')} "
            f"| {metadata.get('breadcrumb', 'unknown')} "
            f"| relevance_score={result['relevance_score']:.4f}"
        )
        print(result["content"])
        print()


if __name__ == "__main__":
    main()