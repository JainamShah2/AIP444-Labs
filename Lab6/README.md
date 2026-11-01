# Lab 6: Product Search

The scripts use the `OPENROUTER_API_KEY` environment variable. Put it in
`Lab6/.env` or set it in the shell. Install dependencies with
`python -m pip install -r requirements.txt`.

## Index and search

1. Run `python indexer.py` to fetch products and create `products.json`,
   `vectors.tsv`, and `metadata.tsv`.
2. Core functions (`searchProducts`, `rerankResults`, `loadDatabase`,
   `dotProduct`, and `serializeProduct`) are in `utils.py`. Run `python
   search.py` for interactive vector search and reranking.
3. Run `python calibrate.py` to print the top three vector matches for the
   scent and quantum-physics queries and calculate a suggested threshold.

The calibration run measured a third-best scent score of `0.3916` and a
best quantum-physics score of `0.1473`, a gap of `0.2443`. Their midpoint is
`0.2694`, which is set as `MIN_SIMILARITY_SCORE` in `utils.py`. Run
`python calibrate.py` again after re-indexing to recalculate the threshold.
If no products meet the similarity threshold for a search, the 20 closest
products are sent to the reranker as a fallback so natural-language queries
aren't rejected solely because their vector scores fall below the cutoff.
Reranker results below `MIN_RERANK_SCORE` (`0.45`) are then excluded to avoid
showing weakly related products for searches the catalog cannot satisfy.

Run the local tests with `python -m unittest -v`.
