"""Evaluate initial retrieval, association rules, and combined ontology expansion."""

import argparse
import csv
import json
import sqlite3
import sys
from pathlib import Path
from statistics import mean

from .association_rules import emit_report, expand
from .ontology_expansion import (
    add_ontology_arguments, combined_report, expanded_ranking, expansion_candidates,
    load_experiment, ontology_options, select_topics,
)
from .preprocess import normalized_tokens, read_tsv
from .retrieve import calibration_path, file_sha256, index_paths, read_queries

EVALUATION_DIR = Path(__file__).resolve().parents[1] / "data" / "evaluation"
DEFAULT_QUERIES = EVALUATION_DIR / "dataset-queries.tsv"
STAGES = {"initial": "initial_results", "ar": "expanded_results", "ar_ontology": "combined_results"}
METRICS = ("precision", "recall", "f1")


def unique_object(pairs):
    values = {}
    for key, value in pairs:
        if key in values:
            raise ValueError(f"Duplicate JSON key: {key}")
        values[key] = value
    return values


def read_qrels(path, queries, documents):
    qrels = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)
    if not isinstance(qrels, dict) or qrels.keys() != queries.keys():
        raise ValueError(f"{path}: include exactly one entry for each query ID in the query file")
    relevant = {}
    for query_id, ids in qrels.items():
        if not isinstance(ids, list) or any(not isinstance(doc, str) for doc in ids):
            raise ValueError(f"{path}: {query_id} needs a completed list of relevant document IDs")
        relevant[query_id] = set(ids)
        if len(relevant[query_id]) != len(ids):
            raise ValueError(f"{path}: duplicate relevant document ID for {query_id}")
        unknown = relevant[query_id] - documents
        if unknown:
            raise ValueError(f"{path}: unknown document IDs for {query_id}: {', '.join(sorted(unknown))}")
    return relevant


def read_reference(path, queries):
    columns = ("query_id", *(f"{stage}_{metric}" for stage in STAGES for metric in METRICS))
    reference = {}
    for number, (query_id, *values) in read_tsv(path, columns):
        percentages = [float(value) for value in values]
        if query_id in reference or not all(0 <= value <= 100 for value in percentages):
            raise ValueError(f"{path}:{number}: expected a unique ID and percentages in [0, 100]")
        reference[query_id] = {
            stage: dict(zip(METRICS, percentages[i:i + len(METRICS)], strict=True))
            for stage, i in zip(STAGES, range(0, len(percentages), len(METRICS)), strict=True)
        }
    if reference.keys() != queries.keys() | {"AVG"}:
        raise ValueError(f"{path}: reference rows must match query IDs and include AVG")
    return reference


def precision(tp, fp):
    # Flowchart | Evaluasi | Hitung Precision dari TP dan FP.
    return tp / (tp + fp) if tp + fp else 0.0


def recall(tp, fn):
    # Flowchart | Evaluasi | Hitung Recall dari TP dan FN.
    return tp / (tp + fn) if tp + fn else 0.0


def f1(precision_score, recall_score):
    # Flowchart | Evaluasi | Hitung F1 dari Precision dan Recall.
    total = precision_score + recall_score
    return 2 * precision_score * recall_score / total if total else 0.0


def metrics_at_cutoff(results, relevant):
    retrieved = {hit["document"] for hit in results}
    tp = len(retrieved & relevant)
    fp = len(retrieved - relevant)
    fn = len(relevant - retrieved)
    precision_score = precision(tp, fp)
    recall_score = recall(tp, fn)
    return {
        "retrieved": len(retrieved), "relevant": len(relevant), "relevant_retrieved": tp,
        "tp": tp, "fp": fp, "fn": fn,
        "precision": precision_score, "recall": recall_score,
        "f1": f1(precision_score, recall_score),
    }


def evaluate(index, ontology, corpus, queries, qrels, options, reference=None, macro_average=False):
    per_query = {}
    for query_id, query in queries.items():
        trace = combined_report(index, ontology, corpus, query, *options)
        scores = {stage: metrics_at_cutoff(trace[key], qrels[query_id]) for stage, key in STAGES.items()}
        topics = sorted(index.vocabulary.match(normalized_tokens(query, index.stopwords)))
        per_query[query_id] = {
            "relevant_documents": sorted(qrels[query_id]),
            "matched_query_topics": topics,
            "indexed_query_topics": [topic for topic in topics if topic in index.semantic.idf],
            "metrics": scores,
            **trace,
        }
        if reference is not None:
            per_query[query_id]["reference_percent"] = reference[query_id]
    report = {
        "query_count": len(per_query),
        "top_k": options[0]["top_k"],
        "queries": per_query,
    }
    if macro_average:
        report["macro_average"] = {
            stage: {
                metric: mean(row["metrics"][stage][metric] for row in per_query.values())
                for metric in METRICS
            }
            for stage in STAGES
        }
    if reference is not None:
        report["reference_macro_percent"] = reference["AVG"]
    return report


def file_identity(path):
    return {"path": str(path), "sha256": file_sha256(path)}


def tune_similarity(index, ontology, corpus, queries, qrels, feedback, max_ontology_topics):
    runs = {}
    thresholds = set()
    for query_id, query in queries.items():
        report = expand(index, corpus, query, **feedback)
        candidates = expansion_candidates(index, ontology, (query, *report["added_terms"]))
        thresholds.update(candidate["similarity"] for candidate in candidates)
        runs[query_id] = report, candidates, {}
    if not thresholds:
        raise ValueError("No scorable CSO candidates for the validation queries. Use queries with CSO coverage.")

    # Prefer the stricter cutoff when multiple thresholds have the same mean F1.
    trials = []
    for threshold in sorted(thresholds | {1.0}, reverse=True):
        values = []
        for query_id, (report, candidates, previous) in runs.items():
            selected = select_topics(candidates, threshold, max_ontology_topics)
            key = tuple(candidate["topic"] for candidate in selected)
            if key not in previous:
                ranking = expanded_ranking(index, report, selected)
                previous[key] = metrics_at_cutoff(ranking, qrels[query_id])["f1"]
            values.append(previous[key])
        trials.append({"threshold": threshold, "mean_f1": mean(values)})
    winner = max(trials, key=lambda trial: trial["mean_f1"])
    return {
        "similarity_method": "branch_similarity",
        "selected_threshold": winner["threshold"],
        "validation_queries": queries,
        "parameters": {
            **feedback,
            "min_support": str(feedback["min_support"]),
            "min_confidence": str(feedback["min_confidence"]),
            "max_ontology_topics": max_ontology_topics,
            "semantic_weight": index.weight,
        },
        "trials": trials,
    }


def validate_held_out_queries(index, queries):
    calibration = {
        normalized_tokens(text, index.stopwords) for text in index.normalization.queries.values()
    }
    overlap = [query_id for query_id, text in queries.items() if normalized_tokens(text, index.stopwords) in calibration]
    if overlap:
        raise ValueError(f"Evaluation queries overlap score calibration: {', '.join(overlap)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", type=Path, default=DEFAULT_QUERIES)
    parser.add_argument("--qrels", type=Path, required=True, help="JSON object mapping query IDs to relevant documents")
    parser.add_argument("--reference", type=Path, help="Published metrics in percent for a custom query set")
    parser.add_argument("--tune-similarity", action="store_true", help="Choose the threshold on development queries")
    parser.add_argument("--macro-average", action="store_true", help="Include optional macro summaries")
    add_ontology_arguments(parser)
    args = parser.parse_args()
    options = ontology_options(parser, args, tuning=args.tune_similarity)
    if args.tune_similarity and args.queries.resolve() == DEFAULT_QUERIES.resolve():
        parser.error("--tune-similarity requires separate validation queries, not the final query file")

    try:
        queries = read_queries(args.queries)
        reference_path = args.reference
        with load_experiment(args) as (index, ontology):
            documents = set(index.documents)
            qrels = read_qrels(args.qrels, queries, documents)
            if args.tune_similarity:
                report = tune_similarity(index, ontology, args.processed_dir, queries, qrels, options[0], options[2])
            else:
                validate_held_out_queries(index, queries)
                reference = read_reference(reference_path, queries) if reference_path else None
                report = evaluate(
                    index, ontology, args.processed_dir, queries, qrels, options, reference, args.macro_average,
                )
            paths = index_paths(args)
            inputs = {
                "queries": args.queries, "qrels": args.qrels, "index": paths["semantic"],
                "keyword_index": paths["keyword"], "calibration": calibration_path(args),
                "ontology": args.ontology,
            }
            if reference_path is not None and not args.tune_similarity:
                inputs["reference"] = reference_path
            report["inputs"] = {name: file_identity(path) for name, path in inputs.items()}
            report["inputs"]["processed_dir"] = str(args.processed_dir)
            report["indexed_document_count"] = len(documents)
            emit_report(report, args.output)
    except (OSError, ValueError, SyntaxError, csv.Error, sqlite3.Error) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
