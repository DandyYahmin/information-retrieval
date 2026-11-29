# syntax=docker/dockerfile:1
FROM python:3.12-slim-bookworm AS pebahasa

ADD --checksum=sha256:3f1ff36fa05bfda97f9cccc6bda501cb47bf800c4c3ec3e75d820ec6dd0a1a5b https://codeload.github.com/pebbie/pebahasa/tar.gz/0e51a72244b146c647625405d84475601c37439d /tmp/pebahasa.tar.gz

WORKDIR /opt/pebahasa
RUN tar -xzf /tmp/pebahasa.tar.gz --strip-components=1 --wildcards \
        '*/hmmtagger' '*/tokenization.py' '*/resource/Lexicon.trn' \
        '*/resource/Ngram.trn' '*/resource/inlex.txt' '*/resource/cattable.txt' \
    && python -m lib2to3 -w -n hmmtagger tokenization.py > /dev/null \
    # The legacy lexicon contains a Windows-1252 character. Resolve model paths
    # independently of the working directory and allow single-token sentences.
    && sed -i \
        -e '1i from pathlib import Path' \
        -e 's/open(self.fileLexicon, "r")/open(self.fileLexicon, "r", encoding="cp1252")/' \
        -e 's@DicLexicon("resource/inlex.txt", "resource/cattable.txt",@DicLexicon(Path(self.fileLexicon).with_name("inlex.txt"), Path(self.fileLexicon).with_name("cattable.txt"),@' \
        -e '/def taggingStr(/,/def taggingFile(/ s/if len(tokens) == 1:/if not line.strip():/' \
        hmmtagger/tagger.py

FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends poppler-utils \
    && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir rdflib==7.1.4

WORKDIR /app
COPY --from=pebahasa /opt/pebahasa /opt/pebahasa
ENV PYTHONPATH=/opt/pebahasa
COPY src/ src/
COPY data/stopwords-id.txt data/stopwords-id.LICENSE data/

CMD ["python", "-m", "src.preprocess"]
