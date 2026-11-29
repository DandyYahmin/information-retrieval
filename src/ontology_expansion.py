"""Expand an association-rule query with topics from the CSO graph."""

import argparse
import csv
import sqlite3
import sys
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path

from rdflib import URIRef

from .association_rules import add_feedback_arguments, emit_report, expand, feedback_options
from .preprocess import normalized_tokens
from .semantic_index import CSO, DESTINATION, TOPIC_PREFIX, read_cso, read_graph
from .retrieve import file_sha256, fraction, open_search, retrieve, validate_corpus


def query_seeds(fragments, vocabulary, stopwords):
    seeds = set()
    existing = set()
    for fragment in fragments:
        words = normalized_tokens(fragment, stopwords)
        existing.update(vocabulary.match(words))
        for position in range(len(words)):
            seeds.update(vocabulary.topics.get(words[position:position + 1], ()))
            seeds.update(vocabulary.topics.get(words[position:position + 2], ()))
    return seeds, existing


class Ontology:
    def __init__(self, graph, labels, broader_links):
        self.graph = graph
        self.labels = labels
        self.parents = defaultdict(set)
        for parent, child in broader_links:
            if parent != child:
                self.parents[child].add(parent)
        self.ancestors = {}

    def super_topics(self, topic):
        if topic not in self.ancestors:
            visited = {topic}
            pending = list(self.parents.get(topic, ()))
            while pending:
                parent = pending.pop()
                if parent not in visited:
                    visited.add(parent)
                    pending.extend(self.parents.get(parent, ()))
            self.ancestors[topic] = visited - {topic}
        return self.ancestors[topic]

    def similarity(self, source, candidate):
        source_parents = self.super_topics(source)
        candidate_parents = self.super_topics(candidate)
        union = source_parents | candidate_parents
        if not union:
            return None
        return len(source_parents & candidate_parents) / len(union)

    def neighbors(self, seeds):
        if not seeds:
            return
        values = " ".join(URIRef(seed).n3() for seed in sorted(seeds))
        rows = self.graph.query(f"""
            PREFIX cso: <{CSO}>
            SELECT DISTINCT ?seed ?candidate ?relation WHERE {{
                VALUES ?seed {{ {values} }}
                {{
                    ?seed (cso:relatedEquivalent|^cso:relatedEquivalent|
                           cso:preferentialEquivalent|^cso:preferentialEquivalent) ?candidate .
                    BIND("equivalent" AS ?relation)
                }} UNION {{
                    ?candidate cso:superTopicOf ?seed .
                    BIND("broader" AS ?relation)
                }} UNION {{
                    ?seed cso:superTopicOf ?candidate .
                    BIND("narrower" AS ?relation)
                }}
                FILTER (?seed != ?candidate && isIRI(?candidate))
            }}
        """)
        for row in rows:
            yield str(row.seed), str(row.candidate), str(row.relation)


def expansion_candidates(index, ontology, fragments):
    seeds, existing = query_seeds(fragments, index.vocabulary, index.stopwords)
    candidates = []
    for seed, topic, relation in ontology.neighbors(seeds):
        if topic in existing or topic in seeds or not topic.startswith(TOPIC_PREFIX) or topic not in index.semantic.idf:
            continue
        score = ontology.similarity(seed, topic)
        label = min(ontology.labels.get(topic, ()), default=None)
        if label and score is not None:
            candidates.append((score, topic, seed, relation, label))

    selected = {}
    for score, topic, seed, relation, label in sorted(candidates, key=lambda row: (-row[0], *row[1:4])):
        selected.setdefault(topic, {
            "topic": topic, "term": label, "seed_topic": seed,
            "relation": relation, "similarity": score,
        })
    return list(selected.values())


def select_topics(candidates, min_similarity, max_ontology_topics):
    selected = [candidate for candidate in candidates if candidate["similarity"] >= min_similarity]
    return selected[:max_ontology_topics]


def expanded_ranking(index, report, selected):
    if not selected:
        return report["expanded_results"]
    labels = tuple(dict.fromkeys(addition["term"] for addition in selected))
    return retrieve(
        index, report["query"], report["parameters"]["top_k"], extra_terms=report["added_terms"],
        extra_topics=(addition["topic"] for addition in selected), extra_topic_labels=labels,
    )


def expand_query_with_cso(index, ontology, report, min_similarity, max_ontology_topics):
    # Flowchart | Ekspansi aturan asosiasi + CSO | Telusuri relasi dan tambahkan topik yang lolos.
    fragments = (report["query"], *report["added_terms"])
    candidates = expansion_candidates(index, ontology, fragments)
    selected = select_topics(candidates, min_similarity, max_ontology_topics)
    labels = tuple(dict.fromkeys(addition["term"] for addition in selected))
    return " ".join((report["expanded_query"], *labels)), selected


def combined_report(index, ontology, corpus, query, feedback, min_similarity, max_ontology_topics):
    report = expand(index, corpus, query, **feedback)
    combined_query, selected = expand_query_with_cso(index, ontology, report, min_similarity, max_ontology_topics)
    report["parameters"].update({
        "min_similarity": min_similarity,
        "max_ontology_topics": max_ontology_topics,
        "similarity_method": "branch_similarity",
    })
    report["ontology_additions"] = selected
    report["combined_query"] = combined_query
    report["combined_results"] = expanded_ranking(index, report, selected)
    return report


def add_ontology_arguments(parser):
    add_feedback_arguments(parser)
    parser.add_argument("--ontology", type=Path, default=DESTINATION)
    parser.add_argument("--min-similarity", type=fraction, help="Calibrated Branch Similarity threshold")
    parser.add_argument("--max-ontology-topics", type=int, help="Optional topic limit for comparison runs")


@contextmanager
def load_experiment(args):
    with open_search(args) as (index, _):
        validate_corpus(index, args.processed_dir)
        expected = index.semantic.ontology_sha256
        if file_sha256(args.ontology) != expected:
            raise ValueError("The ontology differs from the snapshot recorded in the index. Rebuild the indices.")
        graph = read_graph(args.ontology, "nt")
        if file_sha256(args.ontology) != expected:
            raise ValueError("The CSO graph changed while it was being opened.")
        labels, broader_links, _ = read_cso(args.ontology, graph)
        yield index, Ontology(graph, labels, broader_links)


def ontology_options(parser, args, tuning=False):
    feedback = feedback_options(parser, args)
    if args.max_ontology_topics is not None and args.max_ontology_topics < 1:
        parser.error("--max-ontology-topics must be positive")
    if tuning and args.min_similarity is not None:
        parser.error("--tune-similarity chooses the threshold, omit --min-similarity")
    if not tuning and args.min_similarity is None:
        parser.error("--min-similarity is required. Use a threshold obtained on validation queries.")
    return feedback, args.min_similarity, args.max_ontology_topics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    add_ontology_arguments(parser)
    args = parser.parse_args()
    options = ontology_options(parser, args)
    try:
        with load_experiment(args) as (index, ontology):
            report = combined_report(index, ontology, args.processed_dir, args.query, *options)
            emit_report(report, args.output)
    except (OSError, ValueError, SyntaxError, csv.Error, sqlite3.Error) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
