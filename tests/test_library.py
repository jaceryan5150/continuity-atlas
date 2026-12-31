"""Check source boundaries independently of the question generator."""

from hashlib import sha256
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import library


class LibraryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.mail = (b"From: Reception <office@sample.invalid>\r\n"
                     b"Subject: Shift handover\r\nDate: Sat, 01 May 2032 09:00:00 +0000\r\n\r\n"
                     b"The counter opens\r\n   at nine.\r\n")
        self.entry = {"id": "d01", "file": "d01.eml", "title": "Shift handover", "date": "2032-05-01",
                      "sha256": self.save("d01.eml", self.mail)}

    def save(self, name, data):
        (self.folder / name).write_bytes(data)
        return sha256(data).hexdigest()

    def read(self, *entries):
        (self.folder / "index.json").write_text(json.dumps(entries), encoding="utf-8")
        return library.load(self.folder)

    def test_email_body_only_and_unlisted_record_excluded(self):
        self.save("d03.md", b"Extra file outside the manifest")
        self.assertEqual(self.read(self.entry), [
            {**self.entry, "kind": "Email", "text": "The counter opens at nine."}])

    def test_wrong_message_or_non_plain_email(self):
        with self.assertRaisesRegex(ValueError, "date"):
            self.read({**self.entry, "date": "2032-05-02"})
        with self.assertRaisesRegex(ValueError, "title"):
            self.read({**self.entry, "title": "Unrelated"})
        self.entry["sha256"] = self.save("d01.eml", b"Content-Type: text/html\r\n" + self.mail)
        with self.assertRaisesRegex(ValueError, "plain email"):
            self.read(self.entry)

    def test_paths_duplicates_and_unknown_fields_are_rejected(self):
        for change in [{"file": "../d01.eml"}, {"id": "../d01"}, {"file": "d01.exe"},
                       {"file": "d02.eml"}, {"answer": "approved"}, {"id": 1}, {"date": "2032-02-30"}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.read({**self.entry, **change})
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.read(self.entry, self.entry)

    def test_changed_or_oversized_source_stops_ingestion(self):
        self.save("d01.eml", self.mail + b"Added")
        with self.assertRaisesRegex(ValueError, "changed file"):
            self.read(self.entry)
        self.entry["sha256"] = self.save("d01.eml", b"x" * (library.MAX_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "oversized"):
            self.read(self.entry)

    def test_linked_document_is_rejected(self):
        path = self.folder / "d01.eml"
        original = path.rename(self.folder / "copy.eml")
        try:
            path.symlink_to(original)
        except OSError:
            self.skipTest("Symlinks unavailable on this host")
        with self.assertRaisesRegex(ValueError, "regular file"):
            self.read(self.entry)

    def test_pdf_and_transcript_are_checked_separately(self):
        source = next(row for row in json.loads((library.CORPUS / "index.json").read_text(encoding="utf-8"))
                      if row["file"].endswith(".pdf"))
        for key in ("file", "transcript"):
            shutil.copyfile(library.CORPUS / source[key], self.folder / source[key])
        self.assertEqual(self.read(source)[0]["kind"], "PDF")
        with self.assertRaisesRegex(ValueError, "transcript"):
            self.read({**source, "transcript": "../" + source["transcript"]})
        for name in ("sha256", "transcript_sha256"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "changed file"):
                self.read({**source, name: "0" * 64})

    def test_rehashed_transcript_still_needs_to_match_extracted_text(self):
        pdf = {"id": "d09", "file": "d09.pdf", "title": "Practice", "date": "2032-05-01",
               "sha256": self.save("d09.pdf", b"%PDF-1.7"),
               "transcript": "d09.txt", "transcript_sha256": self.save("d09.txt", b"First copy 1/1\n")}
        self.read(pdf)
        with patch("library.subprocess.run") as run:
            def extract(command, **kwargs):
                source, output = command[-2:]
                self.assertEqual(command[:-2], ["pdftotext", "-raw", "-enc", "UTF-8"])
                self.assertEqual(Path(source).read_bytes(), b"%PDF-1.7")
                Path(output).write_bytes(text)

            run.side_effect = extract
            text = b"\xef\xbb\xbfFirst   copy   1 / 1\r\n\f"
            self.assertEqual(library.load(self.folder, verify_pdfs=True)[0]["text"], "First copy 1/1")
            self.assertFalse(Path(run.call_args.args[0][-2]).exists())
            for text in (b"Second copy 1/1", b"First copy 1/2", b"First copy 1-1", b"Firstcopy 1/1"):
                with self.subTest(text=text), self.assertRaisesRegex(ValueError, "differs"):
                    library.load(self.folder, verify_pdfs=True)

    def test_example_document_formats_and_shape(self):
        rows = library.load()
        self.assertEqual({r["kind"] for r in rows}, {"Email", "Note", "PDF"})
        for row in rows:
            self.assertEqual(set(row), {"id", "file", "title", "date", "sha256", "kind", "text"})
            self.assertEqual(" ".join(row["text"].split()), row["text"])

    @unittest.skipUnless(shutil.which("pdftotext"), "Optional Poppler check")
    def test_each_transcript_matches_its_pdf(self):
        self.assertEqual(library.load(verify_pdfs=True), library.load())


if __name__ == "__main__":
    unittest.main()
