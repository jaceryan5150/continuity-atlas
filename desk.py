"""Local evidence desk for a fictional vendor handoff. Only the operator sees the launch link."""

import argparse
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import sqlite3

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


class Handler(BaseHTTPRequestHandler):
    def __init__(self, *args, database, key, profile, temporary, **kwargs):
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
        if self.path not in {"/ask", "/reply", "/lane", "/record", "/recent"}:
            return self.respond(404, {"error": "Unknown route"})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 4096 or self.headers.get_content_type() != "application/json":
                raise ValueError
            data = json.loads(self.rfile.read(size))
            if self.path == "/lane":
                from workspace import dispatch
                result = dispatch(self.database, data, profile=self.profile)
                if not self.profile and data["action"] == "config":
                    result["temporary"] = self.temporary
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
        except (OSError, ValueError, TypeError, KeyError, sqlite3.Error, OverflowError):
            return self.respond(400, {"error": "Check the request, reviewed sources and local journal."})
        self.respond(200, result)


def server(database, *, profile=None, temporary=False):
    if profile is None:
        request(database)
    key = secrets.token_urlsafe(32)
    handler = partial(Handler, database=database, key=key, profile=profile, temporary=temporary)
    return ThreadingHTTPServer(("127.0.0.1", 0), handler), key


def serve(path, view="", *, profile=None, temporary=False):
    httpd, key = server(path, profile=profile, temporary=temporary)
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
