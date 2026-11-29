# ICETISI 2027

This project is a Python research workspace for implementing the query expansion method described by Afuan, Ashari, and Suyanto (2021).

## Directory guides

- [`docs/AGENTS.md`](docs/AGENTS.md) describes the reference paper and how to document implementation choices.
- [`data/AGENTS.md`](data/AGENTS.md) describes the dataset layout and document naming.
- [`data/raw/AGENTS.md`](data/raw/AGENTS.md) describes the input PDF corpus.
- [`data/processed/AGENTS.md`](data/processed/AGENTS.md) describes generated UTF-8 text.
- [`data/ontology/AGENTS.md`](data/ontology/AGENTS.md) describes the pinned Computer Science Ontology and its use in query expansion.
- [`data/evaluation/AGENTS.md`](data/evaluation/AGENTS.md) describes the reference queries, published scores, and relevance judgments.
- [`src/AGENTS.md`](src/AGENTS.md) describes preprocessing, retrieval, both query expansion stages, and evaluation.
- [`tools/AGENTS.md`](tools/AGENTS.md) describes the CSO download and visualization commands.

Read the relevant directory guide before making changes. Add an English `AGENTS.md` for each new project directory and link it from this index.

## Flowchart implementation

The user-approved diagram defines the pipeline. Each orange box maps to one Python module in `src/`, each blue box to a function or method owned by that module, each pink oval to a database or dataset, and each green box to a module input or output. The query input parallelogram is also a module input.

- Start with the [module map](src/AGENTS.md#flowchart-module-map).
- Use the [formula and query inventory](docs/AGENTS.md#flowchart-formulas-and-queries) as the implementation contract.
- Follow the [dataset layout](data/AGENTS.md#flowchart-data-contracts) and the [evaluation plan](data/evaluation/AGENTS.md#flowchart-evaluation-plan).

Use the formulas and candidate queries in the diagram. If implementation needs an additional formula, explain its purpose to the user and obtain a decision before adopting it as part of the experiment.

## Working with the project

- Run `docker compose config --quiet` from the repository root to validate the Docker configuration.
- Run `docker compose run --build --rm preprocess` to extract and clean text from the dataset. The container reads `data/raw/` and writes `data/processed/`.
- Run `docker compose run --build --rm preprocess python -m src.preprocess --tag` to extract, clean, and POS-tag the PDFs in one pass.
- Run `docker compose run --build --rm preprocess python -m src.preprocess --tag-only` to tokenize the Indonesian corpus, remove stopwords, and tag the remaining tokens with PEBAHASA.
- Run `python -m tools.fetch_cso` on the host to download and verify the pinned CSO graph.
- Run `docker compose run --build --rm preprocess python -m src.retrieve index` to build the SQLite and RDF indices after POS tagging.
- Run `docker compose run --rm preprocess python -m src.retrieve calibrate --queries PATH` with a development TSV accessible in the container. Run `docker compose run --rm preprocess python -m src.retrieve search "basis data"` after calibration.
- Run `docker compose run --build --rm preprocess python -m src.association_rules "basis data"` to compare initial and expanded retrieval.
- Run `docker compose run --rm preprocess python -m src.evaluate --tune-similarity --queries PATH --qrels PATH --output PATH` with separate validation queries and judgments to obtain a Branch Similarity threshold.
- Run `docker compose run --rm preprocess python -m src.ontology_expansion "basis data" --min-similarity TAU` to compare all three retrieval stages. Replace `TAU` with the validation result.
- Run `docker compose run --rm preprocess python -m src.evaluate --qrels data/evaluation/dataset-qrels.json --min-similarity TAU --output data/processed/evaluation-dataset.json` to evaluate the local corpus queries.
- Keep experiment inputs and configuration reproducible. Record any deviations from the reference paper when implementing or reporting results.
