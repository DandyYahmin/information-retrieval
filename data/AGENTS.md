# Dataset layout

- [`raw/AGENTS.md`](raw/AGENTS.md) describes source PDFs.
- [`processed/AGENTS.md`](processed/AGENTS.md) describes their generated text counterparts.
- [`ontology/AGENTS.md`](ontology/AGENTS.md) describes the external RDF graph used as an ontology resource.
- [`evaluation/AGENTS.md`](evaluation/AGENTS.md) describes benchmark queries, published scores, and the relevance judgment format.
- [`stopwords-id.txt`](stopwords-id.txt) is the Indonesian stopword resource. Its [license](stopwords-id.LICENSE) is stored alongside it.

The preprocessing command mirrors the source's relative path from `raw/` to `processed/` and replaces the PDF extension with `.txt`. For example, `raw/network/DOC001.pdf` produces `processed/network/DOC001.txt`. Keep filenames stable once they are used for evaluation judgments.

## Flowchart data contracts

The four pink ovals represent the original PDF corpus, the CSO graph, the keyword index, and the semantic index. The preprocessing text and POS sidecars are generated intermediates. Both indices and the qrels identify the same document with its forward-slash path relative to `processed/`, including the `.txt` extension.

Build both indices from the same corpus and preprocessing settings. Keep per-branch document frequencies separate. See [processed artifacts](processed/AGENTS.md#index-and-calibration-artifacts) and [evaluation inputs](evaluation/AGENTS.md#flowchart-evaluation-plan).
