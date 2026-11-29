"""Annotate documents with CSO topics and build their weighted RDF index."""

import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal
from hashlib import file_digest
from pathlib import Path
from urllib.parse import quote

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.exceptions import ParserError
from rdflib.namespace import RDFS

from .keyword_index import document_frequencies, inverse_document_frequency, tf_idf
from .preprocess import corpus_snapshot, normalized_tokens, pos_sentences, read_tsv, write_text

DESTINATION = Path(__file__).resolve().parents[1] / "data" / "ontology" / "CSO.3.5.nt"
TOPIC_PREFIX = "https://cso.kmi.open.ac.uk/topics/"
DEFAULT_ALIASES = DESTINATION.with_name("aliases-id.tsv")
DEFAULT_INDEX = Path("data/processed/semantic-index.ttl")


class Vocabulary:
    def __init__(self, labels):
        self.topics = defaultdict(set)
        for topic, topic_labels in labels.items():
            for label in topic_labels:
                self.topics[tuple(label.split())].add(topic)
        self.lengths = sorted({len(words) for words in self.topics}, reverse=True)

    def segments(self, words):
        """Yield the longest matching label or one unmatched token at each position."""
        position = 0
        while position < len(words):
            for length in self.lengths:
                end = position + length
                if end > len(words):
                    continue
                segment = tuple(words[position:end])
                topics = self.topics.get(segment)
                if topics:
                    yield segment, topics
                    position = end
                    break
            else:
                yield (words[position],), ()
                position += 1

    def matched_topics(self, words):
        for _, topics in self.segments(words):
            yield from topics

    def match(self, words):
        return Counter(self.matched_topics(words))


@dataclass
class IndexedDocument:
    frequencies: dict[str, int]
    weights: dict[str, float]
    norm: float


@dataclass
class SemanticIndex:
    vocabulary: Vocabulary
    stopwords: set[str]
    idf: dict[str, float]
    documents: dict[str, IndexedDocument]
    ontology_sha256: str | None
    corpus_sha256: str | None = None


def build_vocabulary(cso_labels, ontology_path, aliases_path, stopwords):
    labels = {}
    for topic, topic_labels in cso_labels.items():
        if topic.startswith(TOPIC_PREFIX):
            labels[topic] = {
                " ".join(words)
                for label in topic_labels
                if (words := normalized_tokens(label, stopwords))
            }
    if not labels:
        raise ValueError(f"{ontology_path}: no labeled CSO topics found")

    if aliases_path is not None:
        for number, (alias, topic) in read_tsv(aliases_path, ("alias", "topic")):
            words = normalized_tokens(alias, stopwords)
            if topic not in labels or not words:
                raise ValueError(f"{aliases_path}:{number}: expected a nonempty alias and a labeled CSO topic URI")
            labels[topic].add(" ".join(words))
    return Vocabulary(labels)


def match_document_topics(path, vocabulary):
    # Flowchart | Pengindeksan semantik | Anotasi dokumen dengan label CSO terpanjang yang cocok.
    for words in pos_sentences(path):
        yield from vocabulary.matched_topics(words)


def build_index(corpus, ontology_path, aliases_path, stopwords, snapshot=None):
    sidecars, corpus_digest = snapshot if snapshot is not None else corpus_snapshot(corpus, stopwords)
    labels, _, _ = read_cso(ontology_path)
    vocabulary = build_vocabulary(labels, ontology_path, aliases_path, stopwords)
    with ontology_path.open("rb") as source:
        ontology_digest = file_digest(source, "sha256").hexdigest()

    annotations = {document_id: match_document_topics(path, vocabulary) for document_id, path in sidecars.items()}
    idf, documents = weight_topic_documents(annotations)
    return SemanticIndex(vocabulary, stopwords, idf, documents, ontology_digest, corpus_digest), len(sidecars)


def weight_topic_documents(annotations):
    # Flowchart | Pengindeksan semantik | Hitung frekuensi topik dan bobot TF-IDF dokumen.
    frequencies = {document_id: Counter(topics) for document_id, topics in annotations.items()}
    idf = inverse_document_frequency(len(frequencies), document_frequencies(frequencies))
    documents = {}
    for document_id, counts in frequencies.items():
        weights = tf_idf(counts, idf)
        documents[document_id] = IndexedDocument(counts, weights, math.hypot(*weights.values()))
    return idf, documents


CSO = Namespace("http://cso.kmi.open.ac.uk/schema/cso#")
INDEX = Namespace("urn:icetisi:semantic-index:")


def read_graph(path, rdf_format):
    try:
        return Graph().parse(path, format=rdf_format)
    except ParserError as error:
        raise ValueError(f"{path}: {error}") from error


def read_cso(path, graph=None):
    if graph is None:
        graph = read_graph(path, "nt")
    labels = defaultdict(set)
    for topic, label in graph.subject_objects(RDFS.label):
        if isinstance(topic, URIRef) and isinstance(label, Literal) and label.language in ("en", None):
            labels[str(topic)].add(str(label))

    def links(predicate):
        return [
            (str(source), str(target))
            for source, target in graph.subject_objects(predicate)
            if isinstance(source, URIRef) and isinstance(target, URIRef)
        ]

    broader_links = links(CSO.superTopicOf)
    equivalent_links = links(CSO.relatedEquivalent) + links(CSO.preferentialEquivalent)
    return labels, broader_links, equivalent_links


def load_index(path, graph=None):
    if graph is None:
        graph = read_graph(path, "turtle")
    if (INDEX.corpus, INDEX.version, Literal(1)) not in graph:
        raise ValueError(f"{path}: expected a semantic index generated by the index command")

    labels = defaultdict(set)
    for topic, label in graph.subject_objects(INDEX.label):
        labels[str(topic)].add(str(label))
    stopwords = {str(word) for word in graph.objects(INDEX.corpus, INDEX.stopword)}
    idf = {str(topic): float(weight) for topic, weight in graph.subject_objects(INDEX.idf)}
    documents = {}
    for document, document_id in graph.subject_objects(INDEX.documentId):
        norm = graph.value(document, INDEX.norm)
        if norm is None:
            raise ValueError(f"{path}: missing vector norm for {document_id}")
        frequencies = {}
        weights = {}
        for annotation in graph.objects(document, INDEX.annotation):
            topic = graph.value(annotation, INDEX.topic)
            weight = graph.value(annotation, INDEX.weight)
            frequency = graph.value(annotation, INDEX.frequency)
            if topic is None or weight is None or frequency is None:
                raise ValueError(f"{path}: incomplete topic annotation for {document_id}")
            frequencies[str(topic)] = int(frequency)
            weights[str(topic)] = float(weight)
        documents[str(document_id)] = IndexedDocument(frequencies, weights, float(norm))
    digest = graph.value(INDEX.corpus, INDEX.ontologySha256)
    corpus_digest = graph.value(INDEX.corpus, INDEX.corpusSha256)
    return SemanticIndex(
        Vocabulary(labels), stopwords, idf, documents,
        str(digest) if digest is not None else None,
        str(corpus_digest) if corpus_digest is not None else None,
    )


def weight_literal(value):
    # Decimal preserves the precision of the computed weight in Turtle.
    return Literal(Decimal(str(value)))


def save_index(path, index):
    graph = Graph(bind_namespaces="none")
    graph.bind("idx", INDEX)
    graph.add((INDEX.corpus, INDEX.version, Literal(1)))
    if index.ontology_sha256 is not None:
        graph.add((INDEX.corpus, INDEX.ontologySha256, Literal(index.ontology_sha256)))
    if index.corpus_sha256 is not None:
        graph.add((INDEX.corpus, INDEX.corpusSha256, Literal(index.corpus_sha256)))
    for word in index.stopwords:
        graph.add((INDEX.corpus, INDEX.stopword, Literal(word)))
    for words, topics in index.vocabulary.topics.items():
        label = Literal(" ".join(words))
        for topic in topics:
            graph.add((URIRef(topic), INDEX.label, label))
    for topic, weight in index.idf.items():
        graph.add((URIRef(topic), INDEX.idf, weight_literal(weight)))
    for document_id, document in index.documents.items():
        uri = URIRef("urn:icetisi:document:" + quote(document_id))
        graph.add((uri, INDEX.documentId, Literal(document_id)))
        graph.add((uri, INDEX.norm, weight_literal(document.norm)))
        for topic, weight in document.weights.items():
            annotation = BNode()
            graph.add((uri, INDEX.annotation, annotation))
            graph.add((annotation, INDEX.topic, URIRef(topic)))
            graph.add((annotation, INDEX.frequency, Literal(document.frequencies[topic])))
            graph.add((annotation, INDEX.weight, weight_literal(weight)))
    write_text(path, graph.serialize(format="turtle"))
