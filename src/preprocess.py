"""Extract and clean PDF texts, with optional sentence-level PEBAHASA tagging."""

import argparse
import csv
import io
import re
import subprocess
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from unicodedata import normalize

DEFAULT_STOPWORDS = Path(__file__).resolve().parents[1] / "data" / "stopwords-id.txt"


def pdf_to_text(source: Path) -> str:
    # Flowchart | Preprocessing | Ubah PDF menjadi teks.
    result = subprocess.run(
        ["pdftotext", "-enc", "UTF-8", str(source.resolve()), "-"],
        capture_output=True,
        encoding="utf-8",
    )
    if result.returncode:
        detail = result.stderr.strip() or f"exit code {result.returncode}"
        raise ValueError(detail)

    return result.stdout


def trim_trailing_whitespace(raw_text):
    # Flowchart | Preprocessing | Hapus spasi di akhir baris.
    pages = [
        "\n".join(line.rstrip() for line in page.splitlines()).strip("\n")
        for page in raw_text.split("\f")
    ]
    text = "\n\n".join(page for page in pages if page)
    if not text:
        raise ValueError("no extractable text found; OCR may be required")
    return text + "\n"


def write_text(destination: Path, text: str) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=destination.parent, delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(text)
        temporary_path.replace(destination)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def load_stopwords(path: Path) -> set[str]:
    entries = normalize("NFC", path.read_text(encoding="utf-8-sig")).splitlines()
    words = (entry.strip() for entry in entries)
    return {word.casefold() for word in words if word.isalpha()}


def tokenize(sentence: str) -> list[str]:
    # Flowchart | Preprocessing | Ganti karakter nonhuruf dengan spasi, lalu tokenisasi.
    return "".join(
        character if character.isalpha() else " "
        for character in normalize("NFC", sentence)
    ).split()


def remove_stopwords(tokens, stopwords):
    # Flowchart | Preprocessing | Hapus stopword.
    return [token for token in tokens if token.casefold() not in stopwords]


def normalized_tokens(text, stopwords):
    return tuple(token.casefold() for token in remove_stopwords(tokenize(text), stopwords))


def split_document_sentences(text, sentence_splitter):
    # Flowchart | Preprocessing | Pecah teks menjadi kalimat.
    for paragraph in re.split(r"\n\s*\n", text):
        yield from sentence_splitter(" ".join(paragraph.split()))


def tag_words(tokens, tagger, sentence_number):
    # Flowchart | Preprocessing | Lakukan POS tagging pada kata yang dipertahankan.
    tagged = [item.rpartition("/") for item in tagger.taggingStr(" ".join(tokens))]
    if [token for token, _, _ in tagged] != tokens or any(
        not separator or not tag for _, separator, tag in tagged
    ):
        raise ValueError(f"PEBAHASA returned incomplete tags for sentence {sentence_number}")
    return [(token, tag) for token, _, tag in tagged]


def tag_document(text, tagger, sentence_splitter, stopwords):
    output = io.StringIO()
    writer = csv.writer(output, delimiter="\t", lineterminator="\n")
    writer.writerow(("sentence", "token", "tag"))
    for number, sentence in enumerate(split_document_sentences(text, sentence_splitter), 1):
        tokens = remove_stopwords(tokenize(sentence), stopwords)
        if tokens:
            writer.writerows((number, token, tag) for token, tag in tag_words(tokens, tagger, number))
    return output.getvalue()


def load_tagger():
    try:
        import hmmtagger
        from tokenization import sentence_extraction
    except ImportError as error:
        raise ValueError(f"PEBAHASA could not be loaded. Use the Docker image. {error}") from error

    resources = Path(hmmtagger.__file__).resolve().parent.parent / "resource"
    # Match the upstream web service's POS tagger configuration.
    tagger = hmmtagger.MainTagger(
        resources / "Lexicon.trn", resources / "Ngram.trn", NGramType=0, useLexicon=1
    )
    if tagger.bd is None:
        raise ValueError("PEBAHASA could not initialize its model resources")
    return tagger, sentence_extraction


def read_tsv(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source, delimiter="\t", strict=True)
        if next(rows, None) != list(columns):
            raise ValueError(f"{path}: expected columns {', '.join(columns)}")
        for number, row in enumerate(rows, start=2):
            if len(row) != len(columns) or not all(row):
                raise ValueError(f"{path}:{number}: expected {len(columns)} nonempty fields")
            yield number, row


def pos_sentences(path):
    words = []
    previous = 0
    for number, (sentence, token, _) in read_tsv(path, ("sentence", "token", "tag")):
        if not sentence.isascii() or not sentence.isdecimal() or not token.isalpha():
            raise ValueError(f"{path}:{number}: expected a sentence number and a letter-only token")
        sentence = int(sentence)
        if sentence < max(previous, 1):
            raise ValueError(f"{path}:{number}: sentence numbers must be positive and nondecreasing")
        if sentence != previous and words:
            yield words
            words = []
        previous = sentence
        words.append(token.casefold())
    if words:
        yield words


def corpus_snapshot(corpus, stopwords):
    sources = sorted(path for path in corpus.rglob("*.txt") if path.is_file())
    if not sources:
        raise ValueError(f"No .txt documents found in {corpus}")

    digest = sha256("\n".join(sorted(stopwords)).encode("utf-8"))
    sidecars = {}
    for source in sources:
        document_id = source.relative_to(corpus).as_posix()
        sidecar = source.with_suffix(".pos.tsv")
        if not sidecar.is_file():
            raise ValueError(f"Missing POS tags: {sidecar}. Run python -m src.preprocess --tag-only first.")
        digest.update(b"\0" + document_id.encode("utf-8") + b"\0")
        digest.update(sha256(sidecar.read_bytes()).digest())
        sidecars[document_id] = sidecar
    return sidecars, digest.hexdigest()


def tag_existing_texts(parser, args):
    if not args.processed_dir.is_dir():
        parser.error(f"input directory does not exist: {args.processed_dir}")

    stopword_path = args.stopwords.resolve()
    sources = sorted(
        path for path in args.processed_dir.rglob("*.txt")
        if path.is_file() and path.resolve() != stopword_path
    )
    if not sources:
        print(f"No text documents found in {args.processed_dir}")
        return 0

    try:
        stopwords = load_stopwords(stopword_path)
    except (OSError, UnicodeError) as error:
        parser.error(f"could not read stopwords from {args.stopwords}: {error}")

    try:
        tagger, sentence_extraction = load_tagger()
    except (OSError, ValueError) as error:
        parser.error(str(error))

    succeeded = 0
    for source in sources:
        destination = source.with_suffix(".pos.tsv")
        try:
            text = source.read_text(encoding="utf-8")
            tagged = tag_document(text, tagger, sentence_extraction, stopwords)
            write_text(destination, tagged)
        except (OSError, ValueError) as error:
            print(f"{source}: {error}", file=sys.stderr)
            continue
        print(f"{source} -> {destination}")
        succeeded += 1

    failed = len(sources) - succeeded
    print(f"Tagged {succeeded} document(s). Failed {failed}.")
    return int(failed > 0)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    tagging = parser.add_mutually_exclusive_group()
    tagging.add_argument("--tag", action="store_true", help="Also write sentence-level POS sidecars")
    tagging.add_argument("--tag-only", action="store_true", help="Tag existing text files without reading PDFs")
    parser.add_argument("--stopwords", type=Path, default=DEFAULT_STOPWORDS, help="Stopword file for POS tagging")
    args = parser.parse_args()
    if args.tag_only:
        return tag_existing_texts(parser, args)
    if not args.raw_dir.is_dir():
        parser.error(f"input directory does not exist: {args.raw_dir}")

    sources = sorted(
        path for path in args.raw_dir.rglob("*")
        if path.is_file() and path.suffix.lower() == ".pdf"
    )
    if not sources:
        print(f"No PDFs found in {args.raw_dir}")
        return 0

    if args.tag:
        try:
            stopwords = load_stopwords(args.stopwords)
            tagger, split_sentences = load_tagger()
        except (OSError, ValueError) as error:
            parser.error(str(error))

    output_paths = [path.relative_to(args.raw_dir).with_suffix(".txt") for path in sources]
    output_counts = Counter(path.as_posix().casefold() for path in output_paths)
    succeeded = 0
    for source, output_path in zip(sources, output_paths):
        destination = args.processed_dir / output_path
        try:
            if output_counts[output_path.as_posix().casefold()] > 1:
                raise ValueError(f"multiple PDFs map to {output_path}")
            text = trim_trailing_whitespace(pdf_to_text(source))
            if args.tag:
                tagged = tag_document(text, tagger, split_sentences, stopwords)
            write_text(destination, text)
            if args.tag:
                write_text(destination.with_suffix(".pos.tsv"), tagged)
        except (OSError, ValueError) as error:
            print(f"{source}: {error}", file=sys.stderr)
            continue
        print(f"{source} -> {destination}")
        succeeded += 1

    failed = len(sources) - succeeded
    print(f"Processed {succeeded} PDF(s). Failed {failed}.")
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
