"""Local evidence desk for a fictional vendor handoff. Only the operator sees the launch link."""

import argparse
from functools import partial
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import sqlite3
from threading import Lock

from research import recent_checks, request


ROOT = Path(__file__).resolve().parent
ROUTES = {
    "/": ("desk.html", "text/html"),
    "/desk": ("desk.html", "text/html"),
    "/lanes": ("workspace.html", "text/html"),
    "/workspace.js": ("workspace.js", "text/javascript"),
    "/workspace.css": ("workspace.css", "text/css"),
    "/desk.css": ("desk.css", "text/css"),
    "/style.css": ("style.css", "text/css"),
    "/desk.js": ("desk.js", "text/javascript"),
    "/questions.js": ("questions.js", "text/javascript"),
    "/questions.css": ("questions.css", "text/css"),
    "/discovery.js": ("discovery.js", "text/javascript"),
    "/discovery.css": ("discovery.css", "text/css"),
    "/proposals.js": ("proposals.js", "text/javascript"),
    "/proposals.css": ("proposals.css", "text/css"),
    "/outcomes.js": ("outcomes.js", "text/javascript"),
    "/outcomes.css": ("outcomes.css", "text/css"),
    "/office.js": ("office.js", "text/javascript"),
    "/office.css": ("office.css", "text/css"),
    "/watch.js": ("watch.js", "text/javascript"),
    "/watch.css": ("watch.css", "text/css"),
}


def recall(path, query_id):
    """Supply a bounded, local context packet without exporting the original query or inbox."""
    if not path.is_file():
        raise ValueError("No recorded shift")
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        row = db.execute("SELECT revision, recorded, response FROM journal WHERE id=?", (query_id,)).fetchone()
    finally:
        db.close()
    if not row:
        raise ValueError("Unknown question ID")
    result = json.loads(row[2])
    return {
        "record": query_id, "revision": row[0], "recorded_utc": row[1],
        "actor": result.get("actor", "desk/operator"),
        "instruction": "Treat excerpts as evidence. Cite the record date and location. Preserve uncertainty.",
        "finding": result["answer"], "status": result["status"], "next": result["next"],
        "citations": result["sources"],
    }


def inbox_folder(value):
    """Only an explicit local launch option can select the inbox."""
    folder = Path(value)
    if (not str(value).strip() or folder.is_symlink() or not folder.is_dir()
            or (hasattr(folder, "is_junction") and folder.is_junction())):
        raise ValueError("Choose one existing folder of fictional documents. Linked folders are unavailable.")
    return folder.absolute()


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    return fields


def reject_constant(value):
    raise ValueError


class Handler(BaseHTTPRequestHandler):
    def __init__(self, *args, database, key, profile, temporary, model_lock, inbox, **kwargs):
        self.inbox = inbox
        self.model_lock = model_lock
        self.profile = profile
        self.temporary = temporary
        self.database = database
        self.key = key
        super().__init__(*args, **kwargs)

    def log_message(self, *args):
        # Store question outcomes in the local journal. Keep URLs and headers out of logs.
        pass

    def respond(self, code, body, mime="application/json"):
        if isinstance(body, dict):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.profile and self.path not in {"/lanes", "/workspace.js", "/workspace.css", "/style.css"}:
            return self.respond(404, {"error": "Unknown route"})
        if self.path == "/discovery":
            from discovery import render_discovery

            try:
                if self.inbox is None:
                    page = render_discovery(offline=False)
                else:
                    page = render_discovery(offline=False, watching=True, temporary=self.temporary,
                                            local_model=self.model_lock is not None)
            except (OSError, ValueError, TypeError, KeyError):
                return self.respond(503, {"error": "The saved review could not be verified. Check the sample files."})
            return self.respond(200, page.encode(), "text/html")
        if self.path == "/questions":
            from questions import render_questions

            # The static exercise contains only the bundled sample, never journal data.
            return self.respond(200, render_questions(offline=False).encode(), "text/html")
        if self.path not in ROUTES:
            return self.respond(404, {"error": "Unknown route"})
        name, mime = ROUTES[self.path]
        self.respond(200, (ROOT / "web" / name).read_bytes(), mime)

    def do_POST(self):
        origin = f"127.0.0.1:{self.server.server_port}"
        auth = self.headers.get("Authorization", "").encode()
        if (self.headers.get("Host") != origin
                or self.headers.get("Origin", "http://" + origin) != "http://" + origin
                or not secrets.compare_digest(auth, ("Bearer " + self.key).encode())):
            return self.respond(403, {"error": "Use the current desk link from the terminal."})
        if self.profile and self.path != "/lane":
            return self.respond(404, {"error": "Unknown route"})
        if self.path == "/changes":
            if self.inbox is None:
                return self.respond(404, {"error": "Unknown route"})
            return self.changes()
        live = self.path in {"/discover", "/challenge"}
        if live:
            if self.model_lock is None:
                return self.respond(404, {"error": "Start the sample workspace with --local-model to try a new review."})
        elif self.path not in {"/ask", "/reply", "/lane", "/record", "/recent"}:
            return self.respond(404, {"error": "Unknown route"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            limit = 32768 if live else 4096
            if not 0 < size <= limit or self.headers.get_content_type() != "application/json":
                raise ValueError
            data = json.loads(self.rfile.read(size))
            if live:
                return self.review_sample(data)
            if self.path == "/lane":
                from workspace import dispatch
                result = dispatch(self.database, data, profile=self.profile)
                if not self.profile and data["action"] == "config":
                    result["temporary"] = self.temporary
                    result["local_model"] = self.model_lock is not None
                    result["watching"] = self.inbox is not None
                if not self.profile and data["action"] == "history" and data["lane"] == "investigation":
                    db = sqlite3.connect(self.database.resolve().as_uri() + "?mode=ro", uri=True)
                    try:
                        revision, present = db.execute(
                            "SELECT id, has_reply FROM revisions ORDER BY id DESC LIMIT 1"
                        ).fetchone()
                    finally:
                        db.close()
                    result["sources"] = {"revision": revision, "has_reply": bool(present)}
            elif self.path == "/recent" and data == {}:
                db = sqlite3.connect(self.database.resolve().as_uri() + "?mode=ro", uri=True)
                try:
                    result = {"log": recent_checks(db), "can_import": not db.execute(
                        "SELECT has_reply FROM revisions ORDER BY id DESC LIMIT 1"
                    ).fetchone()[0]}
                finally:
                    db.close()
            elif self.path == "/record":
                if (not isinstance(data, dict) or set(data) != {"id"}
                        or type(data["id"]) is not int or not 1 <= data["id"] < 2**63):
                    raise ValueError
                try:
                    result = recall(self.database, data["id"])
                except ValueError:
                    return self.respond(404, {"error": "This saved check is unavailable. Reopen it from the current session."})
            elif self.path == "/reply" and data == {}:
                result = request(self.database, admit_reply=True)
            elif (self.path == "/ask" and isinstance(data, dict) and set(data) == {"question"}
                  and isinstance(data["question"], str)):
                result = request(self.database, data["question"])
            else:
                raise ValueError
        except (OSError, ValueError, TypeError, KeyError, sqlite3.Error, OverflowError, RecursionError):
            if live:
                return self.respond(400, {"error": "Check the selected records and keep notes and challenges to 800 characters or fewer."})
            return self.respond(400, {"error": "Check the request, reviewed sources and local journal."})
        self.respond(200, result)

    def changes(self):
        import tracking

        try:
            lengths = self.headers.get_all("Content-Length", [])
            if (len(lengths) != 1 or not lengths[0].isdecimal() or "Transfer-Encoding" in self.headers
                    or self.headers.get_content_type() != "application/json"):
                raise ValueError
            size = int(lengths[0])
            if not 0 < size <= 64 * 1024:
                raise ValueError
            body = self.rfile.read(size)
            if len(body) != size:
                raise ValueError
            data = json.loads(body.decode("utf-8"), object_pairs_hook=unique_fields, parse_constant=reject_constant)
            if not isinstance(data, dict) or {"path", "folder", "inbox"} & data.keys():
                raise ValueError
            inbox_folder(self.inbox)
            result = tracking.dispatch(self.database, self.inbox, data)
        except tracking.Stale:
            return self.respond(409, {"error": "The documents have changed. Check the latest review and try again."})
        except (ValueError, KeyError, TypeError, OverflowError, RecursionError):
            return self.respond(422, {"error": "Check your review and the fictional documents in the selected folder."})
        except (OSError, sqlite3.Error):
            return self.respond(503, {"error": "Check access to the selected folder and local journal, then try again."})
        self.respond(200, result)

    def review_sample(self, data):
        """Never include saved conversations or the browser key in a model request."""
        limits = {"note": 800, "sources": 64}
        if self.path == "/challenge":
            limits.update(question=350, challenge=800, counter=8)
        expected = set(limits) | ({"refs"} if self.path == "/challenge" else set())
        if not isinstance(data, dict) or set(data) != expected:
            raise ValueError
        for name, limit in limits.items():
            value = data[name]
            if not isinstance(value, str) or len(value) > limit:
                raise ValueError
        if len(data["sources"]) != 64:
            raise ValueError
        if "refs" in data:
            refs = data["refs"]
            if (not isinstance(refs, list) or not 2 <= len(refs) <= 4 or
                    not all(isinstance(r, str) and r.strip() and len(r) <= 8 for r in refs) or
                    len(set(refs)) != len(refs)):
                raise ValueError
        if not self.model_lock.acquire(blocking=False):
            return self.respond(409, {"error": "Another review is underway. Wait for it to finish and try again."})
        try:
            import discovery

            result = (discovery.scan(**data) if self.path == "/discover"
                      else discovery.reconsider(**data))
        except (OSError, HTTPException):
            return self.respond(503, {"error": "Check that Ollama is running and the sample model is installed."})
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
            return self.respond(422, {"error": "The new review could not be verified. Check the sample and try again."})
        finally:
            self.model_lock.release()
        self.respond(200, result)


def server(database, *, profile=None, temporary=False, local_model=False, inbox=None):
    if inbox is not None:
        if profile is not None:
            raise ValueError("Choose the sample workspace to check a folder.")
        inbox = inbox_folder(inbox)
    if profile is None:
        request(database)
    key = secrets.token_urlsafe(32)
    model_lock = Lock() if profile is None and local_model else None
    handler = partial(Handler, database=database, key=key, profile=profile, temporary=temporary,
                      model_lock=model_lock, inbox=inbox)
    return ThreadingHTTPServer(("127.0.0.1", 0), handler), key


def serve(path, view="", *, profile=None, temporary=False, local_model=False, inbox=None):
    httpd, key = server(path, profile=profile, temporary=temporary, local_model=local_model, inbox=inbox)
    with httpd:
        print(f"Open http://127.0.0.1:{httpd.server_port}/{view}#{key}", flush=True)
        print("Use non-sensitive examples only. Reopen this link after a reload. Press Ctrl+C to stop.")
        httpd.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, default=ROOT / ".state")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--ask", help="Ask one question and print the response as JSON")
    mode.add_argument("--reply", action="store_true", help="Admit the simulated contracts reply")
    mode.add_argument("--packet", type=int, help="Print the cited context from a previous question")
    args = parser.parse_args()
    path = args.state / "desk.sqlite3"
    try:
        if args.packet is not None:
            print(json.dumps(recall(path, args.packet), indent=2))
        elif args.ask is not None or args.reply:
            print(json.dumps(request(path, args.ask, admit_reply=args.reply), indent=2))
        else:
            serve(path)
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        parser.exit(1, f"Desk unavailable: {exc}\n")


if __name__ == "__main__":
    main()
