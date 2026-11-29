"""Reproduce diagnostics for the saved local retrieval experiment."""

import json
import math
import platform
import subprocess
from collections import Counter
from decimal import Decimal
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import rdflib
from rdflib import URIRef

from src.association_rules import (
    add_association_terms, applicable_rules, expand, feedback_transactions, find_frequent_itemsets, sentence_items,
)
from src.evaluate import METRICS, STAGES, metrics_at_cutoff, read_qrels
from src.ontology_expansion import expansion_candidates, load_experiment, query_seeds, select_topics
from src.preprocess import load_stopwords, normalized_tokens, pos_sentences, tokenize
from src.retrieve import BRANCHES, cosine_scores, file_sha256, fit_normalization, read_queries
from src.semantic_index import CSO, DESTINATION, TOPIC_PREFIX, Vocabulary, build_vocabulary


DATA = Path("data")
CORPUS = DATA / "processed"
EVALUATION = DATA / "evaluation"
QUERY_FILES = {"C": "calibration-queries.tsv", "V": "validation-queries.tsv", "D": "dataset-queries.tsv"}


def coverage(index, queries):
    rows = {}
    for query_id, text in queries.items():
        words = normalized_tokens(text, index.stopwords)
        topics = index.vocabulary.match(words)
        scores = index.raw_scores(text)
        rows[query_id] = {
            "query": text, "tokens": words,
            "indexed_tokens": sorted(set(words) & index.keyword.idf.keys()),
            "matched_topics": sorted(topics),
            "indexed_topics": sorted(topics.keys() & index.semantic.idf.keys()),
            "branches": {
                branch: {
                    "candidates": len(scores[branch]),
                    "absent": len(index.documents) - len(scores[branch]),
                    "zero_candidates": sum(value == 0 for value in scores[branch].values()),
                    "zero_fraction": 1 - sum(value > 0 for value in scores[branch].values()) / len(index.documents),
                }
                for branch in BRANCHES
            },
        }
    return rows


def cso_trace(index, ontology, row):
    fragments = (row["query"], *row["added_terms"])
    threshold = row["parameters"]["min_similarity"]
    seeds, existing = query_seeds(fragments, index.vocabulary, index.stopwords)
    candidates = expansion_candidates(index, ontology, fragments)
    selected = {item["topic"]: item for item in select_topics(
        candidates, threshold, row["parameters"]["max_ontology_topics"],
    )}
    assert list(selected.values()) == row["ontology_additions"]
    matches = []
    seed_phrases = {}
    for fragment in fragments:
        words = normalized_tokens(fragment, index.stopwords)
        matches.extend({"phrase": " ".join(part), "topics": sorted(topics)}
                       for part, topics in index.vocabulary.segments(words) if topics)
        for position in range(len(words)):
            for size in (1, 2):
                part = words[position:position + size]
                if len(part) == size and part in index.vocabulary.topics:
                    seed_phrases[" ".join(part)] = sorted(index.vocabulary.topics[part])
    neighbors = []
    for seed, topic, relation in sorted(ontology.neighbors(seeds)):
        score = ontology.similarity(seed, topic)
        labels = sorted(ontology.labels.get(topic, ()))
        if topic in existing:
            reason = "already matched"
        elif topic in seeds:
            reason = "already seed"
        elif not topic.startswith(TOPIC_PREFIX):
            reason = "outside topic namespace"
        elif topic not in index.semantic.idf:
            reason = "not indexed"
        elif not labels:
            reason = "missing label"
        elif score is None:
            reason = "empty ancestor union"
        elif score < threshold:
            reason = "below threshold"
        elif topic not in selected:
            reason = "topic cap"
        elif (seed, relation) != (selected[topic]["seed_topic"], selected[topic]["relation"]):
            reason = "another path selected for URI"
        else:
            reason = "accepted"
        neighbors.append({"seed": seed, "topic": topic, "relation": relation, "labels": labels,
                          "similarity": score, "reason": reason})
    return {"matched_fragments": matches, "seed_phrases": seed_phrases, "seeds": sorted(seeds),
            "threshold": threshold, "neighbors": neighbors}


def equivalence(index, ontology, row):
    additions = {hit["topic"]: hit["term"] for hit in row["ontology_additions"]}
    connected = {topic: {topic} for topic in additions}
    edges = []
    for left in additions:
        for predicate in (CSO.relatedEquivalent, CSO.preferentialEquivalent):
            for right_uri in ontology.graph.objects(URIRef(left), predicate):
                right = str(right_uri)
                if right not in additions or left == right:
                    continue
                edges.append([left, right, str(predicate)])
                merged = connected[left] | connected[right]
                for member in merged:
                    connected[member] = merged
    labels = tuple(dict.fromkeys(additions.values()))
    fragments = (row["query"], *row["added_terms"])
    added_tokens = Counter(token for part in labels for token in normalized_tokens(part, index.stopwords))
    keyword = index.keyword_query_weights(fragments, labels)
    original_keyword = index.keyword_query_weights(fragments, ())
    semantic = index.topic_query_weights(fragments, tuple(additions))
    base_counts = Counter(token for part in fragments for token in normalized_tokens(part, index.stopwords))
    return {
        "cso_groups_among_added_uris": sorted({tuple(sorted(group)) for group in connected.values() if len(group) > 1}),
        "asserted_edges": sorted(edges), "labels_by_uri": additions,
        "keyword_weights": {
            word: {"base_count": base_counts[word], "additional_count": added_tokens[word],
                   "before": original_keyword.get(word), "after": keyword.get(word)}
            for word in sorted(base_counts.keys() | added_tokens.keys())
        },
        "semantic_weights_of_added_uris": {topic: semantic.get(topic) for topic in sorted(additions)},
    }


def toy_ar():
    vocabulary = Vocabulary({"phrase": {"naive bayes"}})
    lines = ["naive bayes sentimen", "naive bayes sentimen", "naive bayes berita",
             "sentimen", "berita", "berita"]
    transactions = Counter(sentence_items(line.split(), vocabulary) for line in lines)
    query = sentence_items(("naive", "bayes"), vocabulary)
    counts = find_frequent_itemsets(transactions, Decimal("0.30"), None)
    expected = {frozenset((item,)): 3 for item in ("naive bayes", "sentimen", "berita")}
    expected[frozenset(("naive bayes", "sentimen"))] = 2
    assert counts == expected
    rules = applicable_rules(counts, query, 6, Decimal("0.60"))
    assert len(rules) == 1 and rules[0]["support"] == 2 / 6 and rules[0]["confidence"] == 2 / 3
    assert applicable_rules(counts, query, 6, Decimal("0.70")) == []
    result = add_association_terms("naive bayes", rules)
    assert result == ("naive bayes sentimen", ["sentimen"])

    retrieval_calls = []

    def retrieve(query, top_k, extra_terms, extra_topics, labels):
        retrieval_calls.append((query, top_k, tuple(extra_terms), extra_topics, labels))
        return [{"document": "toy.txt" if not extra_terms else "expanded.txt"}]

    with TemporaryDirectory(prefix="icetisi-ar-audit-") as directory:
        corpus = Path(directory)
        (corpus / "toy.txt").write_text("\n".join(lines), encoding="utf-8")
        rows = ["sentence\ttoken\ttag"]
        rows.extend(f"{number}\t{word}\tNN" for number, line in enumerate(lines, 1) for word in line.split())
        (corpus / "toy.pos.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
        index = SimpleNamespace(retrieve=retrieve, vocabulary=vocabulary, weight=0.5, stopwords=set())
        report = expand(index, corpus, "naive bayes", 1, 1, Decimal("0.30"), Decimal("0.60"), None)
    assert report["rules"] == rules and report["transaction_count"] == 6
    assert retrieval_calls == [("naive bayes", 1, (), (), ()), ("naive bayes", 1, ("sentimen",), (), ())]
    assert report["expanded_results"] == [{"document": "expanded.txt"}]
    return {"sentences": lines, "transactions": [[sorted(k), v] for k, v in transactions.items()],
            "itemsets": [[sorted(k), v] for k, v in counts.items()], "rules": rules, "expanded": result,
            "expansion_retrieval_calls": retrieval_calls}


def metric_checks(report):
    examples = [
        ("empty ranking", [], {"A"}, (0, 0, 1, 0, 0, 0)),
        ("empty relevance", ["B"], set(), (0, 1, 0, 0, 0, 0)),
        ("both empty", [], set(), (0, 0, 0, 0, 0, 0)),
        ("below k", ["A", "B"], {"A", "C", "D"}, (1, 1, 2, 0.5, 1/3, 0.4)),
        ("duplicate", ["A", "A", "B"], {"A", "C"}, (1, 1, 1, 0.5, 0.5, 0.5)),
    ]
    checked = {}
    keys = ("tp", "fp", "fn", *METRICS)
    for name, hits, qrels, expected in examples:
        scores = metrics_at_cutoff([{"document": hit} for hit in hits], qrels)
        assert all(math.isclose(scores[key], target) for key, target in zip(keys, expected, strict=True))
        checked[name] = scores
    for stage, result in STAGES.items():
        for row in report["queries"].values():
            assert metrics_at_cutoff(row[result], set(row["relevant_documents"])) == row["metrics"][stage]
        for metric in METRICS:
            calculated = mean(row["metrics"][stage][metric] for row in report["queries"].values())
            assert math.isclose(calculated, report["macro_average"][stage][metric])
    return checked


def ar_diagnostics(index, row):
    transactions = feedback_transactions(CORPUS, row["feedback_documents"], index.vocabulary)
    total = transactions.total()
    item_counts = Counter()
    for items, count in transactions.items():
        for item in items:
            item_counts[item] += count
    query_items = sentence_items(normalized_tokens(row["query"], index.stopwords), index.vocabulary)
    support = Decimal(row["parameters"]["min_support"])
    actual = find_frequent_itemsets(transactions, support, row["parameters"]["max_itemset_size"])
    rules = applicable_rules(actual, query_items, total, Decimal(row["parameters"]["min_confidence"]))
    initial = {item["document"] for item in row["initial_results"]}
    combined = {item["document"] for item in row["combined_results"]}
    relevant = set(row["relevant_documents"])
    return {
        "transactions": total, "distinct_transactions": len(transactions),
        "saved_transactions": row["transaction_count"],
        "frequent_itemsets": len(actual), "rules": len(rules), "saved_rules": len(row["rules"]),
        "rules_match": rules == row["rules"],
        "threshold_count": math.ceil(total * support),
        "leading_items": sorted(item_counts.items(), key=lambda item: (-item[1], item[0]))[:8],
        "max_item_support": max(item_counts.values(), default=0) / total if total else 0,
        "query_item_counts": {item: item_counts[item] for item in sorted(query_items)},
        "removed": {doc: doc in relevant for doc in sorted(initial - combined)},
        "added": {doc: doc in relevant for doc in sorted(combined - initial)},
    }


def preprocessing(index, report):
    samples = ["C++", "C#", "C", "B2B", "B2C", "SHA-256", "SHA-512", "YOLOv8", "YOLOv5",
               "content dan management system", "content management system"]
    examples = {}
    for sample in samples:
        words = normalized_tokens(sample, index.stopwords)
        examples[sample] = {"tokenized": tokenize(sample), "retained": words,
                            "topics": sorted(index.vocabulary.match(words))}
    sections = ("daftar isi", "daftar pustaka", "references", "perpustakaan suhanah", "perpustakaan universitas")
    markers = {"suhanah university": {"suhanah", "university"},
               "contents heading": {"daftar", "isi"}, "bibliography heading": {"daftar", "pustaka"},
               "bibliography doi": {"doi", "org"}, "bibliography kompas": {"kompas", "multinomial"}}
    tracked_stopwords = load_stopwords(DATA / "stopwords-id.txt")
    feedback = {}
    for document in report["queries"]["D03"]["feedback_documents"]:
        path = CORPUS / document["document"]
        text = path.read_text(encoding="utf-8").casefold().splitlines()
        pos = list(pos_sentences(path.with_suffix(".pos.tsv")))
        feedback[path.name] = {
            "raw_line_occurrences": {label: sum(label in line for line in text) for label in sections},
            "retained_transactions_with_markers": {
                key: sum(terms <= set(words) for words in pos) for key, terms in markers.items()
            },
        }
    example_path = CORPUS / "2111500688-Full Text.pos.tsv"
    section_examples = {"contents": {"flowchart", "split", "dataset"}, "bibliography": {"doi", "org", "electronics"}}
    samples = {section: next((words for words in pos_sentences(example_path) if terms <= set(words)), None)
               for section, terms in section_examples.items()}
    return {"examples": examples, "feedback_d03": feedback,
            "tracked_stopwords_missing_from_index": sorted(tracked_stopwords - index.stopwords),
            "additional_index_stopwords": sorted(index.stopwords - tracked_stopwords),
            "section_samples": samples}


def main():
    args = SimpleNamespace(processed_dir=CORPUS, index=None, keyword_index=None, calibration=None,
                           semantic_weight=0.5, ontology=DESTINATION)
    report_path = CORPUS / "evaluation-dataset.json"
    validation_path = CORPUS / "validation.json"
    final = json.loads(report_path.read_text(encoding="utf-8"))
    validation = json.loads(validation_path.read_text(encoding="utf-8"))
    queries = {key: read_queries(EVALUATION / name) for key, name in QUERY_FILES.items()}
    input_paths = {"index": CORPUS / "semantic-index.ttl", "keyword_index": CORPUS / "keyword-index.sqlite3",
                   "calibration": CORPUS / "score-calibration.json", "ontology": args.ontology}
    current = {key: file_sha256(path) for key, path in input_paths.items()}
    assert all(final["inputs"][key]["sha256"] == value for key, value in current.items())
    with load_experiment(args) as (index, ontology):
        qrels = {}
        for split, prefix, saved in (("D", "dataset", final), ("V", "validation", validation)):
            path = EVALUATION / f"{prefix}-qrels.json"
            assert file_sha256(path) == saved["inputs"]["qrels"]["sha256"]
            assert file_sha256(EVALUATION / QUERY_FILES[split]) == saved["inputs"]["queries"]["sha256"]
            qrels.update(read_qrels(path, queries[split], set(index.documents)))
        assert queries["C"] == index.normalization.queries
        alias_matches = {}
        for path in sorted((DATA / "ontology").glob("aliases-*.tsv")):
            vocab = build_vocabulary(ontology.labels, args.ontology, path, index.stopwords)
            alias_matches[path.as_posix()] = {
                "sha256": file_sha256(path), "recreates_topics": vocab.topics == index.vocabulary.topics,
            }
        norm = index.normalization
        k = norm.normalize("keyword", 0.0)
        s = norm.normalize("semantic", 0.0)
        assert all(hit["sim"] == 0 and hit["sim_normalized"] == s
                   for hit in final["queries"]["D07"]["initial_results"])
        toy_normalization = fit_normalization(
            {"keyword": [0, 0.25, 0.75, 1], "semantic": [0, 0.5, 0.5, 1]}, {}, {},
        )
        tie = 0.5
        before = toy_normalization.normalize("semantic", math.nextafter(tie, -math.inf))
        at = toy_normalization.normalize("semantic", tie)
        assert before == 0 and at == 0.75
        assert cosine_scores({"x": 1}, ["A", "B"], {"A": {}, "B": {"x": 1}}, {"A": 0, "B": 1}) == {"A": 0, "B": 1}
        assert cosine_scores({}, ["A"], {"A": {"x": 1}}, {"A": 1}) == {"A": 0}
        result = {
            "current_git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "runtime_versions": {"python": platform.python_version(), "rdflib": rdflib.__version__},
            "runtime_inputs": {"evaluation_sha256": file_sha256(report_path), "validation_sha256": file_sha256(validation_path),
                               "calibration_queries_sha256": file_sha256(EVALUATION / QUERY_FILES["C"]),
                               "stopwords_sha256": file_sha256(DATA / "stopwords-id.txt"),
                               "corpus_pos_and_stopwords_sha256": index.semantic.corpus_sha256,
                               "alias_vocabulary_comparison": alias_matches, "document_count": len(index.documents)},
            "saved_report_inputs": {"validation": validation["inputs"], "evaluation": final["inputs"]},
            "source_hashes": {path.as_posix(): file_sha256(path) for path in sorted(Path("src").glob("*.py"))},
            "normalized_query_overlap": {
                left + right: [[a, b] for a, x in queries[left].items() for b, y in queries[right].items()
                               if normalized_tokens(x, index.stopwords) == normalized_tokens(y, index.stopwords)]
                for left, right in (("C", "D"), ("C", "V"), ("V", "D"))
            },
            "validation_test_qrel_overlap": {
                v: {d: {"intersection": len(qrels[v] & qrels[d]), "union": len(qrels[v] | qrels[d])}
                    for d in queries["D"]} for v in queries["V"]
            },
            "input_hashes": {key: {"validation": validation["inputs"][key]["sha256"], "evaluation": value}
                             for key, value in current.items()},
            "qrels": {key: len(value) for key, value in qrels.items()},
            "coverage": coverage(index, {key: value for rows in queries.values() for key, value in rows.items()}),
            "zero_and_ties": {"keyword_zero": k, "semantic_zero": s, "synthetic_tied_raw": tie,
                              "synthetic_normalized_before_tie": before, "synthetic_normalized_at_tie": at,
                              "raw_calibration_zero_counts": {
                                  branch: norm.sources[branch].count(0) for branch in BRANCHES
                              },
                              "zero_document_norm_and_zero_query_norm_return_raw_zero": True,
                              "d07_semantic_fusion_constant": args.semantic_weight * s},
            "toy_ar": toy_ar(), "metric_checks": metric_checks(final),
            "preprocessing": preprocessing(index, final),
            "cso_trace": {key: cso_trace(index, ontology, final["queries"][key]) for key in ("D06", "D08", "D10")},
            "equivalence_d06": equivalence(index, ontology, final["queries"]["D06"]),
            "validation_threshold": validation["selected_threshold"],
            "validation_parameters": validation["parameters"],
            "evaluation_parameters": {key: row["parameters"] for key, row in final["queries"].items()},
            "paper_rows": {key: row["metrics"] for key, row in final["queries"].items()},
            "paper_macro": final["macro_average"],
            "support_and_replacements": {key: ar_diagnostics(index, row) for key, row in final["queries"].items()},
        }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
