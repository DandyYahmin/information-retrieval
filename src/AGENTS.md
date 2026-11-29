# Source code

## Flowchart module map

Keep only the seven Python modules below in `src/`, alongside this guide. Shared functions live in the module that owns their process. The [maintenance utilities](../tools/AGENTS.md) run outside the retrieval pipeline.

| Orange box | Python file | Main processes and artifacts |
| --- | --- | --- |
| Preprocessing | [preprocess.py](preprocess.py) | PDF extraction and whitespace cleanup followed by optional sentence splitting, tokenization, stopword removal, and PEBAHASA tagging. Writes text and sentence-level POS sidecars. |
| Document indexing | [keyword_index.py](keyword_index.py) | Counts words and writes weights, document frequencies, norms, and postings to SQLite. |
| Semantic indexing | [semantic_index.py](semantic_index.py) | Matches the longest CSO label or alias, counts topics, and builds weighted annotations for the Turtle index. |
| Hybrid retrieval | [retrieve.py](retrieve.py) | Weights both query vectors, fetches candidates with SQL and SPARQL, computes both cosine scores, normalizes them, and uses weighted CombSUM to rank top-k documents. |
| Association-rule expansion | [association_rules.py](association_rules.py) | Builds transactions from initial top-ranked sentences, mines FP-Growth itemsets, and appends the unique consequents of qualifying rules. |
| Association-rule plus CSO expansion | [ontology_expansion.py](ontology_expansion.py) | Queries CSO for candidates and selects topics using Branch Similarity and the validation threshold. |
| Evaluation | [evaluate.py](evaluate.py) | Compares three rankings against the same relevance judgments and reports precision, recall, and F1 per query. |

## Functions for the blue boxes

| Module | Blue process | Function or method |
| --- | --- | --- |
| `preprocess.py` | Extract PDF text | `pdf_to_text` |
| `preprocess.py` | Remove trailing whitespace | `trim_trailing_whitespace` |
| `preprocess.py` | Split text into sentences | `split_document_sentences` |
| `preprocess.py` | Remove nonletters and tokenize | `tokenize` |
| `preprocess.py` | Remove stopwords | `remove_stopwords` |
| `preprocess.py` | POS-tag words | `tag_words` |
| `keyword_index.py` | Count words and weight with TF-IDF | `weight_keyword_documents` |
| `semantic_index.py` | Match the longest CSO label or alias | `match_document_topics` |
| `semantic_index.py` | Count topics and weight with TF-IDF | `weight_topic_documents` |
| `retrieve.py` | Tokenize and weight the keyword query | `HybridSearch.keyword_query_weights` |
| `retrieve.py` | Map and weight the CSO topic query | `HybridSearch.topic_query_weights` |
| `retrieve.py` | Find keyword candidates | `HybridSearch.keyword_candidates` |
| `retrieve.py` | Find topic candidates | `HybridSearch.topic_candidates` |
| `retrieve.py` | Calculate keyword cosine scores | `HybridSearch.score_keyword_candidates` |
| `retrieve.py` | Calculate semantic cosine scores | `HybridSearch.score_topic_candidates` |
| `retrieve.py` | Normalize keyword scores | `HybridSearch.normalize_keyword_scores` |
| `retrieve.py` | Normalize semantic scores | `HybridSearch.normalize_topic_scores` |
| `retrieve.py` | Fuse scores with CombSUM and take top-k | `HybridSearch.rank_combsum` |
| `association_rules.py` | Form sentence transactions | `feedback_transactions` |
| `association_rules.py` | Find frequent itemsets with FP-Growth | `find_frequent_itemsets` |
| `association_rules.py` | Form and filter association rules | `applicable_rules` |
| `association_rules.py` | Add rule consequents to the original query | `add_association_terms` |
| `ontology_expansion.py` | Find related CSO topics and expand the query with qualifying candidates | `expand_query_with_cso` |
| `evaluate.py` | Calculate precision, recall, and F1 | `precision`, `recall`, and `f1` |

## Preprocessing

Use Poppler through the Docker image. The default command extracts embedded text. Adding `--tag` runs the full preprocessing sequence and writes POS sidecars. Use `python -m src.preprocess --tag-only` to rerun tagging on existing text. It runs the PEBAHASA sentence splitter before replacing nonletters with spaces. It filters stopwords per token without regard to case and tags the retained tokens with the PEBAHASA HMM. Preserve its native labels and the original sentence numbers.

The supplied paper reports 910 stopwords and refers to a character list without publishing either list. The default lexicon is [Stopwords ISO Indonesian](https://github.com/stopwords-iso/stopwords-id/blob/6109494eb4cfebd75c59bd832848374d02f4e907/stopwords-id.txt), vendored as [`data/stopwords-id.txt`](../data/stopwords-id.txt) with its [MIT license](../data/stopwords-id.LICENSE). Of its 758 entries, 736 are single letter-only words. The 22 hyphenated entries cannot match whole tokens after punctuation is removed. Pass `--stopwords` to use a different UTF-8 file with one word per line. Record the lexicon used in each experiment.

The pinned model contains 37 token labels, including punctuation labels, plus two internal sentence boundary markers. The paper describes a 35-tag set. Record the pinned model and its native labels when reporting experiments.

## Hybrid retrieval

`python -m src.retrieve index` stages both indices from the same POS sidecars. `keyword_index.py` provides shared maximum-frequency-normalized TF-IDF. `preprocess.py` identifies the POS corpus snapshot, and `semantic_index.py` handles Turtle and CSO RDF. Semantic indexing consumes the longest normalized label at each position and retains all topic IDs tied on that label. Matching can span tokens made adjacent by stopword removal. POS tags themselves do not constrain matching.

`python -m src.retrieve calibrate --queries PATH` fits the empirical distributions offline. Use at least two distinct nonempty development queries that generate varying scores in both branches. Each query contributes one sample per document per branch. Documents absent from a branch and zero-norm vectors contribute raw zero. The normalizer in `retrieve.py` uses the right-continuous empirical CDF for ties and its generalized inverse on the pooled, linearly scaled samples of both branches. Each branch contributes equally. The calibration JSON records the query sample and hashes of both indices. Recalibrate after rebuilding the indices.

`python -m src.retrieve search QUERY` searches both indices and ranks the union of their candidate IDs. It normalizes both raw scores, applies the fixed-weight CombSUM formula, and sorts ties by document ID. The default semantic weight and result depth are 0.50 and 10. The result includes the two raw cosine scores and their normalized values.

## Association-rule expansion

`python -m src.association_rules QUERY` mines one transaction per retained sentence in the initial hybrid ranking. A transaction contains the longest CSO label or alias matches plus unmatched single tokens. An item appears at most once per sentence. Identical transactions retain their multiplicities. The first FP-Growth scan counts items, and the second filters and orders them before building the tree. Recursive conditional trees produce the counts used in the support and confidence formulas.

The initial settings are ten feedback documents, minimum support 0.20, and minimum confidence 0.10. An optional itemset-size cap is available for comparison runs. The default mines every qualifying size. Consequent terms are deduplicated and scored as separate segments of the expanded query. The report includes both rankings, transactions, and accepted rules.

## Ontology expansion

`python -m src.ontology_expansion QUERY --min-similarity TAU` takes unigrams and adjacent bigrams from the original query and added association terms. SPARQL finds direct broader, narrower, and equivalent neighbors of seed topics. The Branch Similarity score uses the sets of all reachable broader topics, excluding the topic itself. Traversal includes multiple parents and terminates on cycles. Pairs with an empty union have an undefined score and are excluded. Equivalence supplies a candidate relation and uses the same score calculation. For a candidate reached from multiple seeds, retain its highest score. Candidates must have a label and an entry in the semantic index.

The threshold is explicit. The default has no cap on qualifying additions. The semantic branch uses added topic URIs directly and the keyword branch tokenizes their labels. When there are no additions, the prior stage's ranking is reused. Record these choices when comparing with the published method.

## Evaluation

Use `python -m src.evaluate --tune-similarity --queries PATH --qrels PATH --output PATH` with validation queries and their relevance judgments. The command tests observed candidate scores and 1.0 as cutoffs, picks the highest mean F1, prefers the stricter threshold on ties, and records the trials and input hashes. Use the resulting threshold in `python -m src.evaluate --min-similarity TAU --qrels PATH` with held-out queries. Record the validation report with the experiment. The command rejects final queries that overlap score calibration after normalization.

The three rankings use the same two indices, scoring parameters, cutoff, and qrels. Precision uses the number of returned documents up to the cutoff. Recall uses the complete relevant set. Undefined metric ratios are zero. An optional `--macro-average` flag adds separate summaries. Measured scores are fractions and published reference scores are percentages. See the [evaluation data guide](../data/evaluation/AGENTS.md) and the [formula and settings inventory](../docs/AGENTS.md#flowchart-formulas-and-queries).
