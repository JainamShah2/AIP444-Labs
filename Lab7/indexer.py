from pathlib import Path

from chunker import chunk_markdown
from rag_utils import create_embedding_function, get_chroma_client


def main() -> None:
    collection = get_chroma_client().get_or_create_collection(
        name="node-docs",
        embedding_function=create_embedding_function(),
        configuration={
            "hnsw": {
                "space": "cosine",
            }
        },
    )

    docs_dir = Path(__file__).resolve().parent / "docs"
    files = sorted(docs_dir.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"No Markdown files found in {docs_dir}")

    indexed_chunks = 0
    for filepath in files:
        filename = filepath.name
        print(f"Processing {filename}...")
        text = filepath.read_text(encoding="utf-8")
        chunks = chunk_markdown(text, filename)

        if len(chunks) == 0:
            continue

        ids = [c["id"] for c in chunks]
        documents = [c["content"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]
        collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
        )
        indexed_chunks += len(chunks)

    print(f"Indexing complete! Indexed {indexed_chunks} chunks from {len(files)} files.")


if __name__ == "__main__":
    main()