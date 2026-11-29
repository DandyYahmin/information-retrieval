# Processed dataset

This directory holds generated UTF-8 `.txt` files with one file per successfully extracted PDF. Paths mirror [`data/raw/`](../raw/AGENTS.md), with the extension changed to `.txt`.

Regenerate the files with `docker compose run --build --rm preprocess` from the project root. A successful extraction replaces the matching text file. Existing text remains available when extraction fails. Keep punctuation and line structure available for sentence segmentation and phrase extraction. Update the preprocessing code when corpus-wide cleanup rules change.

Run `docker compose run --build --rm preprocess python -m src.preprocess --tag-only` after extracting the Indonesian corpus to tokenize each sentence, remove stopwords, and generate UTF-8 `.pos.tsv` sidecar files. Each row contains a one-based sentence number, a retained token, and its PEBAHASA tag. Sentences with no retained tokens have no rows, so sentence numbering can have gaps. Rerun POS tagging after regenerating the text or changing the stopword list.

The retrieval index defaults to `semantic-index.ttl` in this directory. Rebuild it after changing the corpus, POS sidecars, ontology, aliases, or stopwords. Its result identifiers are forward-slash-separated paths relative to this directory, including the `.txt` extension.

## Index and calibration artifacts

- `keyword-index.sqlite3` stores the full corpus document IDs and word-vector norms, vocabulary document frequencies, and `keyword_postings` keyed by token and document ID with frequency and weight.
- `semantic-index.ttl` is the RDF semantic index. Reuse its document identifiers, annotation paths, topic weights, and norms. Preserve enough corpus and topic frequency data to compute query weights with the same IDF values.
- `score-calibration.json` stores the fitted source distributions and the common target distribution, along with the development queries and both index hashes. Rebuild it after rebuilding the indices.
- The `.pos.tsv` sidecars provide retained tokens grouped by sentence. Association-rule transactions read the sidecars for the initial top-k IDs.
- `evaluation-dataset.json` reports evaluation of the local corpus queries. The current relevance judgments are in [data/evaluation](../evaluation/dataset-qrels.json). Indexing uses the corpus independently of these judgments.
