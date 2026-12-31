"""Read only the small, explicitly listed fictional documents in a reviewed folder."""

from datetime import date
from email import policy
from email.parser import BytesParser
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile

from atlas import require


CORPUS = Path(__file__).resolve().parent / "corpus"
MAX_BYTES = 256 * 1024
KINDS = {".eml": "Email", ".md": "Note", ".pdf": "PDF"}
FIELDS = {"id", "file", "title", "date", "sha256"}


def _read(path, digest=None):
    require(not path.is_symlink() and path.is_file(), f"Expected a regular file: {path.name}")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    require(0 < len(data) <= MAX_BYTES, f"Empty or oversized file: {path.name}")
    if digest is not None:
        require(sha256(data).hexdigest() == digest, f"Review changed file: {path.name}")
    return data


def _email(data, entry):
    message = BytesParser(policy=policy.strict).parsebytes(data)
    require(message.get_content_type() == "text/plain" and not message.is_multipart()
            and not message.is_attachment(), "Expected a plain email")
    dates = message.get_all("Date", [])
    require(len(dates) == 1 and dates[0].datetime and dates[0].datetime.date().isoformat() == entry["date"],
            f"Check email date in {entry['file']}")
    require(message.get_all("Subject", []) == [entry["title"]], f"Check email title in {entry['file']}")
    try:
        return message.get_content(errors="strict")
    except LookupError as exc:
        raise ValueError(f"Unknown character set in {entry['file']}") from exc


def _verify_pdf(data, transcript, name):
    # Some Windows builds require a named input. Verify the exact bytes already checked.
    try:
        with tempfile.TemporaryDirectory(prefix="atlas pdf ") as tmp:
            source, output = Path(tmp) / "source.pdf", Path(tmp) / "source.txt"
            source.write_bytes(data)
            subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", str(source), str(output)],
                           capture_output=True, check=True, timeout=10)
            actual = _read(output)
    except subprocess.CalledProcessError as exc:
        raise ValueError(f"Cannot verify {name}. pdftotext returned {exc.returncode}. Check Poppler.") from exc
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(f"Cannot verify {name}. Check the PDF and Poppler installation.") from exc
    # PDF readers space punctuation differently (e.g. "1 / 1" vs "1/1").
    # Preserve every word, number, symbol and their order, including word boundaries.
    def tokens(content):
        return re.findall(r"\w+|[^\w\s]", content.decode("utf-8-sig"))

    require(tokens(actual) == tokens(transcript), f"PDF text differs from the reviewed transcript for {name}")


def load(folder=CORPUS, *, verify_pdfs=False):
    """Preserve manifest order. Verify source bytes before decoding any document."""
    folder = Path(folder)
    require(not folder.is_symlink() and folder.is_dir(), "Choose a regular document folder")
    entries = json.loads(_read(folder / "index.json").decode("utf-8"))
    require(isinstance(entries, list) and 1 <= len(entries) <= 100, "List 1 to 100 documents")
    documents = []
    seen = set()
    for entry in entries:
        require(isinstance(entry, dict) and FIELDS <= entry.keys()
                and all(isinstance(v, str) and v.strip() for v in entry.values()), "Invalid document entry")
        key, name = entry["id"], entry["file"]
        require(re.fullmatch(r"d[0-9]{2,4}", key) and key not in seen, "Invalid or duplicate document ID")
        seen.add(key)
        suffix = Path(name).suffix
        require(suffix in KINDS and name == key + suffix, "Use an ID followed by .eml, .md or .pdf")
        fields = FIELDS | {"transcript", "transcript_sha256"} if suffix == ".pdf" else FIELDS
        require(entry.keys() == fields, f"Unexpected fields for {name}")
        require(date.fromisoformat(entry["date"]).isoformat() == entry["date"], "Use YYYY-MM-DD dates")
        require(entry["title"].isprintable() and len(entry["title"]) <= 160, "Invalid document title")
        data = _read(folder / name, entry["sha256"])
        if suffix == ".pdf":
            require(data.startswith(b"%PDF-") and entry["transcript"] == key + ".txt", "Invalid PDF or transcript")
            transcript = _read(folder / entry["transcript"], entry["transcript_sha256"])
            if verify_pdfs:
                _verify_pdf(data, transcript, name)
            content = transcript.decode("utf-8")
        elif suffix == ".eml":
            content = _email(data, entry)
        else:
            content = data.decode("utf-8")
        text = " ".join(content.split())
        require(text and len(text) <= 12000 and text.isprintable(), f"Expected short readable text in {name}")
        documents.append({**{k: entry[k] for k in ("id", "file", "title", "date", "sha256")},
                          "kind": KINDS[suffix], "text": text})
    return documents
