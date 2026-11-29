"""Build both indices, calibrate scores, and run hybrid document retrieval."""

import argparse
import csv
import json
import math
import sqlite3
import sys
from bisect import bisect_right
from collections import Counter
from contextlib import closing, contextmanager
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path
from tempfile import TemporaryDirectory

from rdflib import URIRef

from . import keyword_index
from .keyword_index import tf_idf
from .preprocess import DEFAULT_STOPWORDS, corpus_snapshot, load_stopwords, normalized_tokens, read_tsv, write_text
from .semantic_index import (
    DEFAULT_ALIASES, DEFAULT_INDEX, DESTINATION, INDEX, build_index, load_index, read_graph, save_index,
)

CALIBRATION_NAME = "score-calibration.json"


BRANCHES = ("keyword", "semantic")


@dataclass
class ScoreNormalization:
    sources: dict
    target: list
    queries: dict
    indices: dict

    def normalize(self, branch, score):
        source = self.sources[branch]
        cumulative_count = bisect_right(source, score)
        # Each source has the same sample size. The smallest target quantile
        # whose empirical CDF reaches this percentile is the generalized inverse.
        position = cumulative_count * len(BRANCHES) - 1
        return self.target[max(0, position)]

    def save(self, path):
        write_text(path, json.dumps({
            "version": 1, "sources": self.sources, "target": self.target,
            "queries": self.queries, "indices": self.indices,
        }, indent=2) + "\n")


def fit_normalization(scores, queries, indices):
    sources = {branch: sorted(scores[branch]) for branch in BRANCHES}
    target = []
    for branch, values in sources.items():
        if not values or values[0] == values[-1]:
            raise ValueError(f"Calibration needs varying {branch} scores. Use representative queries for both branches.")
        minimum, maximum = values[0], values[-1]
        target.extend((value - minimum) / (maximum - minimum) for value in values)
    return ScoreNormalization(sources, sorted(target), queries, indices)


def load_normalization(path, indices):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"{path}: run python -m src.retrieve calibrate first") from error
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError(f"{path}: expected a score calibration file")
    if data.get("indices") != indices:
        raise ValueError(f"{path}: calibration belongs to different indices. Recalibrate with the current indices.")

    def valid_scores(values):
        return isinstance(values, list) and bool(values) and all(
            type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 1 for value in values
        ) and values == sorted(values)

    source = data.get("sources")
    target = data.get("target")
    queries = data.get("queries")
    if not (
        isinstance(source, dict) and set(source) == set(BRANCHES)
        and all(valid_scores(source[branch]) for branch in BRANCHES)
        and len(source["keyword"]) == len(source["semantic"])
        and valid_scores(target) and len(target) == len(BRANCHES) * len(source["keyword"])
        and isinstance(queries, dict) and len(queries) >= 2
        and all(isinstance(query, str) and query.strip() for query in queries.values())
    ):
        raise ValueError(f"{path}: incomplete or invalid score distributions")
    return ScoreNormalization(source, target, queries, indices)


def read_queries(path):
    queries = {}
    for number, (query_id, text) in read_tsv(path, ("query_id", "query")):
        if query_id in queries or not query_id.strip() or not text.strip():
            raise ValueError(f"{path}:{number}: expected a unique query ID and a nonempty query")
        queries[query_id] = text
    if not queries:
        raise ValueError(f"{path}: no evaluation queries found")
    return queries


def file_sha256(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def build_indices(corpus, ontology, aliases, stopwords, semantic_path, keyword_path):
    snapshot = corpus_snapshot(corpus, stopwords)
    sidecars, corpus_digest = snapshot
    index, count = build_index(corpus, ontology, aliases, stopwords, snapshot)
    semantic_path.parent.mkdir(parents=True, exist_ok=True)
    keyword_path.parent.mkdir(parents=True, exist_ok=True)
    with (
        TemporaryDirectory(dir=semantic_path.parent) as rdf_directory,
        TemporaryDirectory(dir=keyword_path.parent) as sqlite_directory,
    ):
        rdf_output = Path(rdf_directory) / semantic_path.name
        sqlite_output = Path(sqlite_directory) / keyword_path.name
        save_index(rdf_output, index)
        keyword_index.build_index(sqlite_output, sidecars, corpus_digest)
        if corpus_snapshot(corpus, stopwords)[1] != corpus_digest:
            raise ValueError("The corpus changed during indexing. Rebuild both indices.")
        rdf_output.replace(semantic_path)
        sqlite_output.replace(keyword_path)
    return count


def cosine_scores(query_weights, candidates, vectors, norms):
    query_norm = math.hypot(*query_weights.values())
    scores = {}
    for document_id in candidates:
        denominator = norms[document_id] * query_norm
        if denominator == 0:
            scores[document_id] = 0.0
            continue
        vector = vectors[document_id]
        numerator = math.fsum(vector.get(feature, 0.0) * weight for feature, weight in query_weights.items())
        scores[document_id] = min(1.0, numerator / denominator)
    return scores


class HybridSearch:
    def __init__(self, semantic, graph, keyword, weight, normalization=None):
        self.semantic = semantic
        self.graph = graph
        self.keyword = keyword
        self.weight = weight
        self.normalization = normalization
        self.semantic_norms = {document_id: document.norm for document_id, document in semantic.documents.items()}
        self.semantic_vectors = {document_id: document.weights for document_id, document in semantic.documents.items()}
        if set(semantic.documents) != set(keyword.norms) or semantic.corpus_sha256 != keyword.corpus_sha256:
            raise ValueError("The two indices do not describe the same corpus snapshot. Rebuild both indices.")

    @property
    def documents(self):
        return self.semantic.documents

    @property
    def vocabulary(self):
        return self.semantic.vocabulary

    @property
    def stopwords(self):
        return self.semantic.stopwords

    def keyword_query_weights(self, fragments, extra_topic_labels):
        # Flowchart | Pencarian hibrida | Tokenisasi dan hitung TF-IDF kueri kata kunci.
        counts = Counter()
        for fragment in (*fragments, *extra_topic_labels):
            counts.update(normalized_tokens(fragment, self.stopwords))
        return tf_idf(counts, self.keyword.idf)

    def topic_query_weights(self, fragments, extra_topics):
        # Flowchart | Pencarian hibrida | Petakan kueri ke topik CSO dan hitung TF-IDF.
        counts = Counter()
        for fragment in fragments:
            counts.update(self.vocabulary.match(normalized_tokens(fragment, self.stopwords)))
        counts.update(extra_topics)
        return tf_idf(counts, self.semantic.idf)

    def keyword_candidates(self, tokens):
        # Flowchart | Pencarian hibrida | Ambil dokumen dengan kata yang cocok melalui SQL.
        rows = keyword_index.postings_query(self.keyword.connection, "DISTINCT document_id", tokens)
        return {document_id for document_id, in rows}

    def topic_candidates(self, topics):
        # Flowchart | Pencarian hibrida | Ambil dokumen dengan topik yang cocok melalui SPARQL.
        if not topics:
            return set()
        values = " ".join(URIRef(topic).n3() for topic in sorted(topics))
        rows = self.graph.query(
            f"""
            PREFIX idx: <{INDEX}>
            SELECT DISTINCT ?documentId WHERE {{
                VALUES ?topic {{ {values} }}
                ?doc idx:documentId ?documentId ;
                     idx:annotation/idx:topic ?topic .
            }}
            """
        )
        return {str(row.documentId) for row in rows}

    def score_keyword_candidates(self, query_weights, candidates):
        # Flowchart | Pencarian hibrida | Hitung cosine similarity kata kunci ksim(d, q).
        return cosine_scores(query_weights, candidates, self.keyword.weights(query_weights), self.keyword.norms)

    def score_topic_candidates(self, query_weights, candidates):
        # Flowchart | Pencarian hibrida | Hitung cosine similarity topik sim(d, q).
        return cosine_scores(query_weights, candidates, self.semantic_vectors, self.semantic_norms)

    def raw_scores(self, query, extra_terms=(), extra_topics=(), extra_topic_labels=()):
        fragments = (query, *extra_terms)
        keyword_weights = self.keyword_query_weights(fragments, extra_topic_labels)
        topic_weights = self.topic_query_weights(fragments, extra_topics)
        return {
            "keyword": self.score_keyword_candidates(keyword_weights, self.keyword_candidates(keyword_weights)),
            "semantic": self.score_topic_candidates(topic_weights, self.topic_candidates(topic_weights)),
        }

    def normalize_keyword_scores(self, scores, candidates):
        # Flowchart | Pencarian hibrida | Normalisasi skor ksim(d, q).
        return {
            document_id: self.normalization.normalize("keyword", scores.get(document_id, 0.0))
            for document_id in candidates
        }

    def normalize_topic_scores(self, scores, candidates):
        # Flowchart | Pencarian hibrida | Normalisasi skor sim(d, q).
        return {
            document_id: self.normalization.normalize("semantic", scores.get(document_id, 0.0))
            for document_id in candidates
        }

    def rank_combsum(self, scores, keyword_normalized, semantic_normalized, top_k):
        # Flowchart | Pencarian hibrida | Hitung CombSUM, urutkan skor, lalu ambil top-k.
        ranked = []
        for document_id in keyword_normalized:
            ksim = keyword_normalized[document_id]
            sim = semantic_normalized[document_id]
            ranked.append({
                "document": document_id,
                "score": self.weight * sim + (1 - self.weight) * ksim,
                "ksim": scores["keyword"].get(document_id, 0.0),
                "sim": scores["semantic"].get(document_id, 0.0),
                "ksim_normalized": ksim,
                "sim_normalized": sim,
            })
        return sorted(ranked, key=lambda hit: (-hit["score"], hit["document"]))[:top_k]

    def retrieve(self, query, top_k, extra_terms=(), extra_topics=(), extra_topic_labels=()):
        if self.normalization is None:
            raise ValueError("Hybrid ranking requires calibrated score distributions.")
        scores = self.raw_scores(query, extra_terms, extra_topics, extra_topic_labels)
        candidates = scores["keyword"].keys() | scores["semantic"].keys()
        keyword = self.normalize_keyword_scores(scores["keyword"], candidates)
        semantic = self.normalize_topic_scores(scores["semantic"], candidates)
        return self.rank_combsum(scores, keyword, semantic, top_k)


def retrieve(index, query, top_k, extra_terms=(), extra_topics=(), extra_topic_labels=()):
    return index.retrieve(query, top_k, extra_terms, extra_topics, extra_topic_labels)


def index_paths(args):
    return {
        "semantic": args.index or args.processed_dir / DEFAULT_INDEX.name,
        "keyword": args.keyword_index or args.processed_dir / keyword_index.INDEX_NAME,
    }


def calibration_path(args):
    return args.calibration or args.processed_dir / CALIBRATION_NAME


@contextmanager
def open_search(args, calibrated=True):
    paths = index_paths(args)
    try:
        identities = {name: file_sha256(path) for name, path in paths.items()}
    except FileNotFoundError as error:
        raise ValueError(f"{error.filename}: run python -m src.retrieve index first") from error
    graph = read_graph(paths["semantic"], "turtle")
    semantic = load_index(paths["semantic"], graph)
    with closing(sqlite3.connect(paths["keyword"].resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        keyword = keyword_index.KeywordIndex(connection)
        if any(file_sha256(path) != identities[name] for name, path in paths.items()):
            raise ValueError("An index changed while it was being opened. Retry with the current indices.")
        normalization = load_normalization(calibration_path(args), identities) if calibrated else None
        yield HybridSearch(semantic, graph, keyword, args.semantic_weight, normalization), identities


def validate_corpus(search, corpus):
    if corpus_snapshot(corpus, search.stopwords)[1] != search.semantic.corpus_sha256:
        raise ValueError("Current POS sidecars differ from the indices. Rebuild and recalibrate before expansion.")


def calibrate(search, queries, indices):
    normalized = {normalized_tokens(query, search.stopwords) for query in queries.values()}
    if len(normalized - {()}) < 2:
        raise ValueError("Calibration needs at least two distinct nonempty normalized queries.")
    samples = {branch: [] for branch in BRANCHES}
    for query in queries.values():
        scores = search.raw_scores(query)
        for branch in BRANCHES:
            samples[branch].extend(scores[branch].get(document_id, 0.0) for document_id in search.documents)
    return fit_normalization(samples, queries, indices)


def fraction(text):
    try:
        value = float(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError("expected a number from 0 to 1") from error
    if not 0 <= value <= 1:
        raise argparse.ArgumentTypeError("expected a number from 0 to 1")
    return value


def add_index_arguments(parser):
    parser.add_argument("--processed-dir", type=Path, default=DEFAULT_INDEX.parent)
    parser.add_argument("--index", type=Path, help="Semantic Turtle index")
    parser.add_argument("--keyword-index", type=Path, help="SQLite keyword index")


def add_search_arguments(parser):
    add_index_arguments(parser)
    parser.add_argument("--calibration", type=Path, help="Fitted score distributions")
    parser.add_argument("--semantic-weight", type=fraction, default=0.5, help="Semantic weight in CombSUM")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("index", help="Build the SQLite and RDF indices from POS sidecars")
    add_index_arguments(build)
    build.add_argument("--ontology", type=Path, default=DESTINATION)
    build.add_argument("--stopwords", type=Path, default=DEFAULT_STOPWORDS)
    aliases = build.add_mutually_exclusive_group()
    aliases.add_argument("--aliases", type=Path, default=DEFAULT_ALIASES)
    aliases.add_argument("--no-aliases", action="store_true")

    calibration = commands.add_parser("calibrate", help="Fit empirical distributions using development queries")
    add_index_arguments(calibration)
    calibration.add_argument("--queries", type=Path, required=True, help="Calibration TSV with query_id and query")
    calibration.add_argument("--calibration", type=Path, help="Output calibration JSON file")
    calibration.set_defaults(semantic_weight=0.5)

    search = commands.add_parser("search", help="Rank candidates using both indices and calibrated CombSUM")
    add_search_arguments(search)
    search.add_argument("query")
    search.add_argument("--top-k", type=int, default=10)
    args = parser.parse_args()

    try:
        paths = index_paths(args)
        if args.command == "index":
            if paths["semantic"].suffix.lower() != ".ttl" or paths["keyword"].suffix.lower() != ".sqlite3":
                build.error("use .ttl for the semantic index and .sqlite3 for the keyword index")
            count = build_indices(
                args.processed_dir, args.ontology, None if args.no_aliases else args.aliases,
                load_stopwords(args.stopwords), paths["semantic"], paths["keyword"],
            )
            print(f"Indexed {count} document(s) in {paths['semantic']} and {paths['keyword']}")
        elif args.command == "calibrate":
            output = calibration_path(args)
            if output.suffix.lower() != ".json":
                calibration.error("--calibration must use the .json extension")
            queries = read_queries(args.queries)
            with open_search(args, calibrated=False) as (engine, identities):
                calibrate(engine, queries, identities).save(output)
            print(f"Calibrated both score branches with {len(queries)} queries in {output}")
        else:
            if args.top_k < 1:
                search.error("--top-k must be positive")
            with open_search(args) as (engine, _):
                print(json.dumps(retrieve(engine, args.query, args.top_k), indent=2))
    except (OSError, ValueError, SyntaxError, csv.Error, sqlite3.Error) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
