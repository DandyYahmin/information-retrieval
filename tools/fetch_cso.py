"""Download and verify the pinned Computer Science Ontology release."""

import sys
from hashlib import file_digest, sha256
from io import BytesIO
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

FILENAME = "CSO.3.5.nt"
TOPIC_PREFIX = "https://cso.kmi.open.ac.uk/topics/"
URL = f"https://cso.kmi.open.ac.uk/download/version-3.5/{FILENAME}.zip"
ARCHIVE_SHA256 = "47e535468e3c9fb9e9da91bc97a3756d472ce8513bd72b094dcd67c65e78d5cc"
RDF_SHA256 = "95dd78e0263bc30e96d32ecb61f0e1609ee93c9b04d068de169b1cf1774f1201"
DESTINATION = Path(__file__).resolve().parents[1] / "data" / "ontology" / FILENAME


def verify_rdf(path: Path) -> bool:
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest() == RDF_SHA256


def main() -> int:
    try:
        if DESTINATION.is_file() and verify_rdf(DESTINATION):
            print(f"CSO already verified at {DESTINATION}")
            return 0

        with urlopen(URL, timeout=60) as response:
            archive_bytes = response.read()
        if sha256(archive_bytes).hexdigest() != ARCHIVE_SHA256:
            raise ValueError("the downloaded archive does not match the pinned SHA-256")

        with TemporaryDirectory(dir=DESTINATION.parent) as directory:
            extracted = Path(directory) / FILENAME
            with ZipFile(BytesIO(archive_bytes)) as archive:
                with archive.open(FILENAME) as source, extracted.open("wb") as output:
                    copyfileobj(source, output)
            if not verify_rdf(extracted):
                raise ValueError("the extracted graph does not match the pinned SHA-256")
            extracted.replace(DESTINATION)
    except (OSError, ValueError, BadZipFile) as error:
        print(f"Could not fetch CSO: {error}", file=sys.stderr)
        return 1

    print(f"Downloaded and verified CSO at {DESTINATION}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
