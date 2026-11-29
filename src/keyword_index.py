"""Build and read the SQLite keyword postings used by hybrid retrieval."""

import math
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from itertools import batched

from .preprocess import pos_sentences

INDEX_NAME = "keyword-index.sqlite3"


def document_frequencies(documents):
    return Counter(feature for counts in documents.values() for feature in counts)


def inverse_document_frequency(document_count, frequencies):
    return {feature: math.log(document_count / count) for feature, count in frequencies.items()}


def tf_idf(counts, idf):
    maximum = max(counts.values(), default=1)
    return {feature: (count / maximum) * idf[feature] for feature, count in counts.items() if feature in idf}


def count_keyword_documents(sidecars):
    documents = {}
    for document_id, sidecar in sidecars.items():
        counts = Counter()
        for words in pos_sentences(sidecar):
            counts.update(words)
        documents[document_id] = counts
    return documents


def weight_keyword_documents(sidecars):
    # Flowchart | Pengindeksan dokumen | Hitung frekuensi kata dan bobot TF-IDF dokumen.
    documents = count_keyword_documents(sidecars)
    frequencies = document_frequencies(documents)
    idf = inverse_document_frequency(len(documents), frequencies)
    weights = ((document_id, counts, tf_idf(counts, idf)) for document_id, counts in documents.items())
    return frequencies, idf, weights


def build_index(path, sidecars, corpus_digest):
    frequencies, idf, weighted_documents = weight_keyword_documents(sidecars)

    with closing(sqlite3.connect(path)) as connection, connection:
        connection.executescript("""
            CREATE TABLE metadata (corpus_sha256 TEXT NOT NULL);
            CREATE TABLE documents (document_id TEXT PRIMARY KEY, norm REAL NOT NULL);
            CREATE TABLE vocabulary (token TEXT PRIMARY KEY, df INTEGER NOT NULL, idf REAL NOT NULL);
            CREATE TABLE keyword_postings (
                token TEXT NOT NULL,
                document_id TEXT NOT NULL,
                frequency INTEGER NOT NULL,
                weight REAL NOT NULL,
                PRIMARY KEY (token, document_id)
            ) WITHOUT ROWID;
        """)
        connection.execute("INSERT INTO metadata VALUES (?)", (corpus_digest,))
        connection.executemany(
            "INSERT INTO vocabulary VALUES (?, ?, ?)",
            ((token, df, idf[token]) for token, df in sorted(frequencies.items())),
        )
        for document_id, counts, weights in weighted_documents:
            connection.execute("INSERT INTO documents VALUES (?, ?)", (document_id, math.hypot(*weights.values())))
            connection.executemany(
                "INSERT INTO keyword_postings VALUES (?, ?, ?, ?)",
                ((token, document_id, counts[token], weights[token]) for token in sorted(weights)),
            )


def postings_query(connection, columns, tokens):
    for batch in batched(tokens, connection.getlimit(sqlite3.SQLITE_LIMIT_VARIABLE_NUMBER)):
        placeholders = ",".join("?" for _ in batch)
        yield from connection.execute(
            f"SELECT {columns} FROM keyword_postings WHERE token IN ({placeholders})", batch
        )


class KeywordIndex:
    def __init__(self, connection):
        self.connection = connection
        self.corpus_sha256, = connection.execute("SELECT corpus_sha256 FROM metadata").fetchone()
        self.norms = dict(connection.execute("SELECT document_id, norm FROM documents"))
        self.idf = dict(connection.execute("SELECT token, idf FROM vocabulary"))

    def weights(self, tokens):
        vectors = defaultdict(dict)
        for document_id, token, weight in postings_query(self.connection, "document_id, token, weight", tokens):
            vectors[document_id][token] = weight
        return vectors
