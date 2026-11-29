"""Expand a query with association rules mined from initially retrieved documents."""

import argparse
import csv
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .preprocess import normalized_tokens, pos_sentences, write_text
from .retrieve import add_search_arguments, open_search, retrieve, validate_corpus


@dataclass
class FPNode:
    item: str = ""
    count: int = 0
    parent: "FPNode | None" = field(default=None, repr=False)
    children: dict[str, "FPNode"] = field(default_factory=dict, repr=False)


def build_tree(paths, minimum_count):
    frequencies = Counter()
    for items, count in paths:
        for item in items:
            frequencies[item] += count
    frequent = {item: count for item, count in frequencies.items() if count >= minimum_count}

    root = FPNode()
    headers = defaultdict(list)
    for items, count in paths:
        node = root
        ordered = sorted((item for item in items if item in frequent), key=lambda item: (-frequent[item], item))
        for item in ordered:
            child = node.children.get(item)
            if child is None:
                child = FPNode(item=item, parent=node)
                node.children[item] = child
                headers[item].append(child)
            child.count += count
            node = child
    return frequent, headers


def prefix_path(node):
    items = []
    ancestor = node.parent
    while ancestor.parent is not None:
        items.append(ancestor.item)
        ancestor = ancestor.parent
    return items, node.count


def mine_itemsets(paths, minimum_count, max_size, suffix=frozenset()):
    """Yield itemsets with their support counts from weighted conditional FP-trees."""
    frequencies, headers = build_tree(paths, minimum_count)
    for item in sorted(frequencies, key=lambda key: (frequencies[key], key)):
        itemset = suffix | {item}
        yield itemset, frequencies[item]
        if max_size is None or len(itemset) < max_size:
            yield from mine_itemsets(
                [prefix_path(node) for node in headers[item]], minimum_count, max_size, itemset
            )


def sentence_items(words, vocabulary):
    return frozenset(" ".join(segment) for segment, _ in vocabulary.segments(words))


def feedback_transactions(corpus, hits, vocabulary):
    # Flowchart | Ekspansi aturan asosiasi | Bentuk transaksi dari kalimat dokumen top-k.
    corpus = corpus.resolve()
    transactions = Counter()
    for hit in hits:
        document = corpus / hit["document"]
        if document.suffix != ".txt" or not document.resolve().is_relative_to(corpus):
            raise ValueError(f"Invalid document path in the semantic index: {hit['document']}")
        sidecar = document.with_suffix(".pos.tsv")
        if not sidecar.resolve().is_relative_to(corpus):
            raise ValueError(f"POS tags must be inside the corpus: {sidecar}")
        if not document.is_file() or not sidecar.is_file():
            raise ValueError(f"Missing document or POS tags for {document}. Use the corpus that built the index.")
        transactions.update(sentence_items(words, vocabulary) for words in pos_sentences(sidecar))
    return transactions


def find_frequent_itemsets(transactions, min_support, max_size):
    # Flowchart | Ekspansi aturan asosiasi | Cari frequent itemsets dengan FP-Growth.
    total = transactions.total()
    if not total:
        return {}
    numerator, denominator = min_support.as_integer_ratio()
    minimum_count = (total * numerator + denominator - 1) // denominator
    return dict(mine_itemsets(list(transactions.items()), minimum_count, max_size))


def applicable_rules(counts, query_items, total, min_confidence):
    # Flowchart | Ekspansi aturan asosiasi | Bentuk aturan dan saring berdasarkan confidence.
    numerator, denominator = min_confidence.as_integer_ratio()
    rules = []
    for itemset, count in counts.items():
        antecedent = itemset & query_items
        consequent = itemset - query_items
        if not antecedent or not consequent:
            continue
        antecedent_count = counts[antecedent]
        if count * denominator >= antecedent_count * numerator:
            rules.append({
                "antecedent": sorted(antecedent),
                "consequent": sorted(consequent),
                "support_count": count,
                "antecedent_count": antecedent_count,
                "support": count / total,
                "confidence": count / antecedent_count,
            })
    return sorted(
        rules, key=lambda rule: (-rule["confidence"], -rule["support_count"], rule["antecedent"], rule["consequent"])
    )


def add_association_terms(query, rules):
    # Flowchart | Ekspansi aturan asosiasi | Tambahkan konsekuen aturan yang lolos ke kueri awal.
    terms = list(dict.fromkeys(term for rule in rules for term in rule["consequent"]))
    expanded_query = " ".join((query.strip(), *terms)) if terms else query
    return expanded_query, terms


def expand(index, corpus, query, feedback_docs, top_k, min_support, min_confidence, max_itemset_size):
    baseline = retrieve(index, query, max(feedback_docs, top_k))
    feedback = baseline[:feedback_docs]
    query_items = sentence_items(normalized_tokens(query, index.stopwords), index.vocabulary)
    transactions = feedback_transactions(corpus, feedback, index.vocabulary)
    counts = find_frequent_itemsets(transactions, min_support, max_itemset_size) if query_items else {}
    rules = applicable_rules(counts, query_items, transactions.total(), min_confidence)
    expanded_query, terms = add_association_terms(query, rules)
    return {
        "query": query,
        "expanded_query": expanded_query,
        "added_terms": terms,
        "parameters": {
            "feedback_docs": feedback_docs,
            "top_k": top_k,
            "min_support": str(min_support),
            "min_confidence": str(min_confidence),
            "max_itemset_size": max_itemset_size,
            "semantic_weight": index.weight,
        },
        "feedback_documents": feedback,
        "transaction_count": transactions.total(),
        "rules": rules,
        "initial_results": baseline[:top_k],
        "expanded_results": retrieve(index, query, top_k, extra_terms=terms) if terms else baseline[:top_k],
    }


def probability(text):
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise argparse.ArgumentTypeError("expected a number between 0 and 1") from None
    if not value.is_finite() or not 0 < value <= 1:
        raise argparse.ArgumentTypeError("expected a number greater than 0 and at most 1")
    return value


def add_feedback_arguments(parser):
    add_search_arguments(parser)
    parser.add_argument("--feedback-docs", type=int, default=10)
    parser.add_argument("--top-k", type=int, default=10)
    parser.add_argument("--min-support", type=probability, default="0.20")
    parser.add_argument("--min-confidence", type=probability, default="0.10")
    parser.add_argument("--max-itemset-size", type=int, help="Optional itemset limit for comparison runs")
    parser.add_argument("--output", type=Path, help="Save the report as UTF-8 JSON instead of printing it")


def feedback_options(parser, args):
    if args.feedback_docs < 1 or args.top_k < 1:
        parser.error("--feedback-docs and --top-k must be positive")
    if args.max_itemset_size is not None and args.max_itemset_size < 2:
        parser.error("--max-itemset-size must be at least 2")
    if args.output is not None and args.output.suffix.lower() != ".json":
        parser.error("--output must use the .json extension")
    return {
        "feedback_docs": args.feedback_docs, "top_k": args.top_k,
        "min_support": args.min_support, "min_confidence": args.min_confidence,
        "max_itemset_size": args.max_itemset_size,
    }


def emit_report(report, destination):
    output = json.dumps(report, indent=2)
    if destination is None:
        print(output)
    else:
        write_text(destination, output + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    add_feedback_arguments(parser)
    args = parser.parse_args()
    options = feedback_options(parser, args)

    try:
        with open_search(args) as (index, _):
            validate_corpus(index, args.processed_dir)
            report = expand(index, args.processed_dir, args.query, **options)
            emit_report(report, args.output)
    except (OSError, ValueError, SyntaxError, csv.Error, sqlite3.Error) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
