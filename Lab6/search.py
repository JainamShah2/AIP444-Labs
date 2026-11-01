from utils import BASE_DIR, loadDatabase, searchProducts


def main() -> None:
    products = loadDatabase()
    while True:
        try:
            query = input("What are you looking for? ")
        except (EOFError, KeyboardInterrupt):
            print()
            return

        results = searchProducts(query, products)
        if not results:
            print("I'm sorry, we don't have anything like that in stock.")
            continue

        print(f"Found {len(results)} matches:")
        for rank, product in enumerate(results, start=1):
            print(
                f"{rank}. {product['title']} - ${product['price']} "
                f"[Rerank: {product['rerank_score']:.4f} | "
                f"Vector: {product['vector_score']:.4f}]"
            )


if __name__ == "__main__":
    main()
