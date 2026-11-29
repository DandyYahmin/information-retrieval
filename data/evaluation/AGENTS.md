# Evaluation data

Relevance judgments map each query ID to a list of relevant document IDs. Use paths relative to the processed corpus with forward slashes and the `.txt` extension. Enter an empty list only after judging that the corpus contains no relevant documents for that query. The evaluator treats unlisted documents as nonrelevant and rejects incomplete judgments and unknown IDs.

## Flowchart evaluation plan

Use the same relevance judgments for the initial, association-rule, and association-rule-plus-CSO top-k lists. Join by query ID and document ID. Each variant uses the same corpus, result cutoff, and scoring settings.

Count TP as relevant IDs returned in the top-k, FP as returned IDs absent from the relevant set, and FN as relevant IDs absent from the top-k. Apply the three formulas in the [formula inventory](../../docs/AGENTS.md#flowchart-formulas-and-queries). Carry forward the evaluator's zero-denominator convention and record it with the results. Report the three metrics per query and variant.

Keep the final queries in `dataset-queries.tsv` separate from calibration and validation queries. A development query TSV uses the same `query_id` and `query` columns. Calibration needs only queries. Threshold tuning also needs a qrels JSON for its own validation query IDs. Save the tuning report and use its `selected_threshold` for the held-out evaluation.

## Local calibration and validation inputs

[`calibration-queries.tsv`](calibration-queries.tsv) contains 14 development queries drawn from terminology in the corpus and configured vocabulary. Calibration uses raw retrieval scores and needs no relevance labels. [`validation-queries.tsv`](validation-queries.tsv) contains six separate development queries for selecting the Branch Similarity cutoff. Relevance labels in [`validation-qrels.json`](validation-qrels.json) apply to the same 100-document corpus. The three sets have distinct normalized query strings. The calibration set excludes direct translations of the benchmark queries.

The provisional validation judgments were created with model assistance. The review used titles, full-text searches for Indonesian and English topic variants, and targeted implementation or results excerpts for candidate documents. The relevance decision used evidence of substantive work in the document. Related work, bibliographies, definitions, and proposals for future work alone do not qualify. Retrieval rankings and published scores were not used to create the labels. No independent human review has been recorded.

| Validation query | Evidence required |
| --- | --- |
| V01 sentiment analysis | An analysis or classifier of sentiment applied to the study's own data. |
| V02 search engine optimization | A concrete SEO design, implementation, or test for the study's own website. |
| V03 web sales and service systems | A custom web sales/e-commerce application, operational service system, or CRM/E-CRM implementation. |
| V04 cryptography and data security | Cryptography, audio steganography, or login-log access security implemented for data protection. |
| V05 clustering and pattern mining | Clustering, frequent-pattern/association-rule mining, or topic modeling applied to the study's data. |
| V06 decision support and intelligent systems | A decision support system (SAW, Profile Matching, AHP), classifier, detector, game AI, or IoT automation workflow. |

## Local corpus topics

Use [`dataset-queries.tsv`](dataset-queries.tsv) with [`dataset-qrels.json`](dataset-qrels.json) to evaluate information needs drawn from the 100 local theses. Query IDs D01 through D10 identify this experiment. Each of the three retrieval variants uses the same local relevance judgments. Apply the existing score calibration and the threshold selected on the validation queries. Compare the variants within this set. The published scores describe a different corpus and query set.

The provisional judgments were made with model assistance using titles, abstracts, searches for topic variants across the processed corpus, and targeted excerpts from methods and implementation. The retrieval rankings for these queries were generated after the judgments were written. Independent human review remains pending. A relevant document uses or evaluates the method or technology in its own study. Related work, definitions, and future work alone are insufficient.

| Query | Evidence required |
| --- | --- |
| D01 | Applies or evaluates Naive Bayes on the study's own data. |
| D02 | Implements or evaluates sentiment analysis on the study's own dataset. |
| D03 | Implements or evaluates an intelligent system, classifier, detector, game AI, or IoT automation workflow. |
| D04 | Applies AES encryption, including AES variants or use in a hybrid system. |
| D05 | Implements or evaluates cryptography, audio steganography, or login-log access security for data protection. |
| D06 | Applies clustering, frequent-pattern/association-rule mining, or topic modeling to the study's data. |
| D07 | Uses Laravel to implement the study's own application or prototype. A reference to an unspecified PHP framework is insufficient. |
| D08 | Implements a website or e-commerce system using WordPress/WooCommerce or a Content Management System (CMS). |
| D09 | Designs or implements a custom web sales/e-commerce application or a CRM/E-CRM customer-service system. |
| D10 | Implements a decision support system (SAW, Profile Matching, AHP) or product-bundling strategy. |

All 10 queries have at least 10 relevant documents (ranging from 10 to 19), and every document in the 100-document processed corpus is covered by at least one query in `dataset-qrels.json`. Similarly, `validation-queries.tsv` and `validation-qrels.json` cover all 100 processed documents across `V01`–`V06` (13 to 22 relevant documents per query).

See the [experiment audit](../../docs/audit-experiment.md) for the replay command, verified inputs, metrics, and differences from the saved run. The replay uses the existing POS sidecars, indices, and calibration. The semantic index contains 157 additional stopwords beyond `data/stopwords-id.txt`. The saved validation report used a different semantic index and calibration and selected `0.0`. The saved evaluation used `0.1`.

### Recorded run notes

- **Aliases:** [`aliases-id-local.tsv`](../ontology/aliases-id-local.tsv) includes 14 additional Indonesian-to-CSO v3.5 mappings covering `D01`–`D10` and `V01`–`V06` terms (`enkripsi`, `enkripsi aes`, `kriptografi`, `keamanan data`, `klasifikasi`, `sistem cerdas`, `klasterisasi`, `asosiasi data`, `aturan asosiasi`, `sistem rekomendasi`, `rekomendasi`, `penjualan`, `aplikasi penjualan`, `sistem manajemen konten`).
- **Association rules (`min_support = 0.20`, `min_confidence = 0.10`):** The replay generates 8,917–13,817 sentence transactions per query. D02 and D06 meet minimum support for the singleton `data`. None of the ten queries forms an accepted rule (`added_terms = []`), leaving `ar` identical to `initial`. See the [audit diagnostics](experiment-diagnostics.json) for counts and document changes per query.
- **Macro-average (`evaluation-dataset.json`, `min_similarity = 0.1`, `top_k = 10`):** `initial` and `ar` achieve Precision `0.8900`, Recall `0.6500`, F1 `0.7448`; `ar_ontology` achieves Precision `0.8600`, Recall `0.6338`, F1 `0.7236`. (With `min_similarity = 1.0`, `ar_ontology` achieves Precision `0.8800`, Recall `0.6442`, F1 `0.7374`.)
