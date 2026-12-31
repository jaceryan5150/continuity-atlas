"""Read a selected folder of short fictional documents, one level at a time."""

from contextlib import ExitStack
from datetime import date
from email import policy
from email.errors import MessageError
from email.header import decode_header
from email.parser import BytesParser
from hashlib import sha256
from itertools import islice
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile

from library import KINDS, MAX_BYTES


MAX_ENTRIES = 100
FORMATS = {**KINDS, ".txt": "Note"}
MONTHS = "January February March April May June July August September October November December".split()
STAMP = re.compile(r"(\d{4}-\d\d-\d\d|\d{1,2} (?:" + "|".join(MONTHS) + r") \d{4})$", re.I)


class _Issue(ValueError):
    """A short message safe to show without disclosing a path or document text."""


def _linked(info):
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT


def _read(path, directory=None):
    # Check before opening so pipes and devices are never treated as documents.
    original = os.lstat(path, dir_fd=directory)
    if _linked(original) or original.st_nlink != 1 or not stat.S_ISREG(original.st_mode):
        raise _Issue("Use a regular file in this folder, without links or subfolders.")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags, dir_fd=directory), "rb") as stream:
        current = os.fstat(stream.fileno())
        if not os.path.samestat(current, original) or current.st_nlink != 1:
            raise _Issue("The file changed while opening. Try again.")
        data = stream.read(MAX_BYTES + 1)
    if not data or len(data) > MAX_BYTES:
        raise _Issue(f"Use a nonempty file of at most {MAX_BYTES // 1024} KiB.")
    return data


def _email(data, fallback):
    try:
        mail = BytesParser(policy=policy.strict).parsebytes(data, headersonly=True)
        if (mail.get_content_type() != "text/plain" or mail.is_attachment() or mail.get_filename()
                or mail.get("Content-Transfer-Encoding", "7bit").lower() not in
                {"7bit", "8bit", "quoted-printable", "base64"}):
            raise _Issue("Save just the plain email body, without HTML or attachments.")
        dates, titles = mail.get_all("Date", []), mail.get_all("Subject", [])
        if len(dates) > 1 or (dates and not dates[0].datetime) or len(titles) > 1:
            raise _Issue("Check the email date and subject headers.")
        # Header objects can silently replace invalid bytes even with a strict policy.
        for key, value in mail.raw_items():
            if key.lower() == "subject":
                for part, charset in decode_header(value):
                    if isinstance(part, bytes):
                        part.decode(charset or "ascii")
        title = str(titles[0]) if titles else fallback
        if "\ufffd" in title:
            raise _Issue("Save the subject as UTF-8.")
        day = dates[0].datetime.date().isoformat() if dates else "Undated"
        return title, day, mail.get_content(errors="strict")
    except (MessageError, LookupError, UnicodeError, RecursionError) as exc:
        raise _Issue("Save the email again as plain UTF-8 with valid headers.") from exc


def _pdf(data, folder):
    if not data.startswith(b"%PDF-"):
        raise _Issue("Save a valid PDF with selectable text.")
    tool = shutil.which("pdftotext")
    # Windows can search the working directory before PATH. Never run an input.
    if not tool or Path(tool).parent.samefile(folder) or Path(tool).resolve().is_relative_to(folder.resolve()):
        raise _Issue("Install Poppler's pdftotext outside the selected folder or supply a text note.")
    # Only the checked bytes and two temporary filenames reach Poppler.
    with tempfile.TemporaryDirectory(prefix="atlas intake ") as tmp:
        source, output = Path(tmp) / "source.pdf", Path(tmp) / "source.txt"
        source.write_bytes(data)
        try:
            subprocess.run([str(Path(tool).resolve()), "-raw", "-enc", "UTF-8", str(source), str(output)],
                           cwd=tmp, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           check=True, timeout=10)
        except (OSError, subprocess.SubprocessError) as exc:
            raise _Issue("Check Poppler and provide an unlocked PDF with selectable text.") from exc
        return _read(output).decode("utf-8-sig")


def _heading(body, fallback, pdf):
    """Use header dates only. Never infer a document date from a deadline in prose."""
    lines = [" ".join(line.split()) for line in body.splitlines() if line.strip()][:3]
    title, day = fallback, "Undated"
    if lines and lines[0].startswith("# "):
        title = lines[0][2:]
    # The sample stationery has a dated letterhead, an all-caps department and a title.
    letterhead = pdf and len(lines) == 3 and lines[1].isupper() and STAMP.search(lines[0])
    if letterhead:
        title = lines[2]
    for i, line in enumerate(lines[:2]):
        match = STAMP.search(line)
        if not match:
            continue
        if line[:match.start()].strip().lower() not in ("", "date:") and not (letterhead and i == 0):
            continue
        parts = match[0].split()
        if len(parts) == 1:
            day = date.fromisoformat(parts[0]).isoformat()
        else:
            day = date(int(parts[2]), MONTHS.index(parts[1].title()) + 1, int(parts[0])).isoformat()
        break
    return title, day


def _extract(folder, path, data, digest, kind):
    if kind == "Email":
        title, day, body = _email(data, path.stem)
    else:
        body = _pdf(data, folder) if kind == "PDF" else data.decode("utf-8-sig")
        title, day = _heading(body, path.stem, kind == "PDF")
    title, text = " ".join(title.split()), " ".join(body.split())
    if not title.isprintable() or not title or len(title) > 160:
        raise _Issue("Use a short, readable filename or title.")
    if not text.isprintable() or not text or len(text) > 12000:
        raise _Issue("Supply readable, selectable text up to 12,000 characters.")
    return {"file": path.name, "kind": kind, "title": title, "date": day, "text": text,
            "sha256": digest}


def read_folder(folder, known=()):
    """Return new records in filename order and problems. Exact copies count once."""
    seen, records, issues = set(known), [], []
    with ExitStack() as stack:
        try:
            if not folder or str(folder).startswith(("//", "\\\\")):
                raise ValueError
            folder = Path(folder)
            original = folder.lstat()
            if _linked(original) or not stat.S_ISDIR(original.st_mode):
                raise ValueError
            # Pin the selected directory on systems with descriptor-relative I/O.
            directory = None
            if os.scandir in os.supports_fd:
                directory = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                stack.callback(os.close, directory)
                if not os.path.samestat(original, os.fstat(directory)):
                    raise ValueError
            with os.scandir(folder if directory is None else directory) as listing:
                names = sorted(entry.name for entry in islice(listing, MAX_ENTRIES + 1))
        except (TypeError, ValueError, OSError):
            return [], ["Choose a readable local folder without links."]
        if len(names) > MAX_ENTRIES:
            return [], [f"Choose a smaller folder with at most {MAX_ENTRIES} entries."]
        for name in names:
            if name.startswith("."):
                continue
            if not name.isprintable() or "\\" in name:
                issues.append("Rename the file with a plain, readable filename.")
                continue
            path = Path(name)
            kind = FORMATS.get(path.suffix.lower())
            if not kind:
                issues.append(f"{name} — Use .eml, .md, .txt or .pdf files directly in the folder.")
                continue
            try:
                data = _read(folder / path if directory is None else path, directory)
                digest = sha256(data).hexdigest()
                if digest not in seen:
                    records.append(_extract(folder, path, data, digest, kind))
                    seen.add(digest)
            except _Issue as exc:
                issues.append(f"{name} — {exc}")
            except (ValueError, OSError):
                issues.append(f"{name} — Check file access, dates and UTF-8 text.")
    return records, issues
