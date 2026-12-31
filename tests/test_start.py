"""Portable launcher, isolation and browser transport."""

from contextlib import contextmanager, redirect_stdout
import http.client
import io
import json
from pathlib import Path, PureWindowsPath
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch

import console
from desk import server
from projects import project
import start


@contextmanager
def running_server(path, profile=None):
    httpd, key = server(path, profile=profile)
    with httpd:
        worker = Thread(target=httpd.serve_forever, kwargs={"poll_interval": .02})
        worker.start()
        try:
            yield httpd.server_address, key
        finally:
            httpd.shutdown()
            worker.join()


class LauncherTests(unittest.TestCase):
    def test_builtin_layout_and_extra_labels(self):
        self.assertEqual(start.layout("python3", "console.py", console.BASE),
                         (start.ROOT / "observatory.kdl").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "lanes.json"
            cfg.write_text('["triage"]', encoding="utf-8-sig")
            lanes = console.lane_names(cfg)
            self.assertEqual(lanes, (*console.BASE, "triage"))
            for malformed in ['["a b"]', '["ops","ops"]', '["operations"]', '{}', '[1]']:
                cfg.write_text(malformed, encoding="utf-8")
                with self.assertRaises(ValueError):
                    console.lane_names(cfg)
            exe = r"C:\Program Files\Python\python.exe"
            script = PureWindowsPath(r"C:\Space Lab\console.py")
            layout = start.layout(exe, script, lanes)
            self.assertIn('command=' + json.dumps(exe), layout)
            self.assertIn('"C:/Space Lab/console.py" "triage" "--windows-pane"', layout)
            self.assertIn('name="triage/operator"', layout)

    def test_zellij_launch_arguments(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(start, "STATE", Path(tmp)), \
                patch("start.shutil.which", return_value="zellij"), patch("start.subprocess.run") as run:
            start.open_zellij()
            file = Path(tmp) / "workspace.kdl"
            run.assert_called_once_with(["zellij", "--new-session-with-layout", str(file)], cwd=start.ROOT)
            self.assertIn(json.dumps((start.ROOT / "console.py").as_posix(), ensure_ascii=False),
                          file.read_text(encoding="utf-8"))

    def test_tour_preserves_uncertainty(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            thread, = start.tour(Path(tmp))
        self.assertEqual(thread["status"], "resolved")
        self.assertEqual([e["agent"] for e in thread["events"]], [None, "iris", "iris", None])
        self.assertIn("Open question", thread["events"][1]["body"])
        self.assertIn("duty superintendent", thread["events"][2]["body"])
        self.assertIn("hold", thread["events"][3]["body"])

    def test_morning_review_web_version_uses_no_local_history(self):
        from questions import render_questions
        from research import request
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "desk.sqlite3"
            request(path, "A local question that must stay in the journal")
            with running_server(path) as (address, key):
                conn = http.client.HTTPConnection(*address, timeout=4)
                try:
                    conn.request("GET", "/questions")
                    response = conn.getresponse()
                    page = response.read().decode()
                    self.assertEqual(response.status, 200)
                    self.assertEqual(page, render_questions(offline=False))
                    self.assertNotIn(key, page)
                    self.assertNotIn("A local question", page)
                    self.assertIn('src="/questions.js"', page)
                finally:
                    conn.close()

    def test_blank_workspace_does_not_serve_the_example_desk(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile = project("studio", root=Path(tmp), create=["migration", "investigation"])
            path = profile.directory / "console.sqlite3"
            kdl = start.layout("python", "console.py", profile.lanes, profile)
            self.assertIn('"--project" "studio" "migration"', kdl)
            self.assertIn('name="studio/investigation/operator"', kdl)
            with running_server(path, profile) as (address, key):
                for route, fields, expected in [
                    ("/lane", {"action": "config"}, 200),
                    ("/lane", {"action": "admit", "lane": "investigation"}, 400),
                    ("/lane", {"action": "check", "lane": "investigation", "thread": 1}, 400),
                    ("/lane", {"action": "history", "lane": "operations"}, 400),
                    ("/questions", None, 404), ("/questions.js", None, 404), ("/questions.css", None, 404),
                    ("/reply", {}, 404), ("/ask", {"question": "Who?"}, 404), ("/desk", None, 404),
                ]:
                    conn = http.client.HTTPConnection(*address, timeout=4)
                    try:
                        conn.request("GET" if fields is None else "POST", route, json.dumps(fields),
                                     {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
                        response = conn.getresponse()
                        self.assertEqual(response.status, expected)
                        payload = json.loads(response.read())
                        if expected == 200:
                            self.assertEqual(payload, {"project": "studio", "lanes": list(profile.lanes)})
                    finally:
                        conn.close()
            self.assertFalse((profile.directory / "desk.sqlite3").exists())

    def test_browser_actions_require_a_session_and_survive_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "desk.sqlite3"

            def fetch(address, key, payload=None, route="/lane"):
                conn = http.client.HTTPConnection(*address, timeout=4)
                try:
                    if payload is None:
                        conn.request("GET", route)
                    else:
                        conn.request("POST", route, json.dumps(payload), {
                            "Content-Type": "application/json", "Authorization": "Bearer " + key})
                    resp = conn.getresponse()
                    return resp.status, resp.read()
                finally:
                    conn.close()

            msg = dict(lane="operations", action="ask", destination="migration", body="Ready?")
            with running_server(path) as (address, key):
                for route in ("/lanes", "/workspace.js", "/workspace.css", "/desk"):
                    code, content = fetch(address, key, route=route)
                    self.assertEqual(code, 200)
                    self.assertNotIn(key.encode(), content)
                self.assertEqual(fetch(address, "", msg)[0], 403)
                self.assertEqual(fetch(address, key, dict(msg, agent="iris"))[0], 400)
                self.assertEqual(fetch(address, key, msg)[0], 200)
            with running_server(path) as (address, new_key):
                self.assertEqual(fetch(address, key, msg)[0], 403)
                code, body = fetch(address, new_key, dict(lane="migration", action="history"))
                self.assertEqual(code, 200)
                self.assertEqual(json.loads(body)["threads"][0]["events"][0]["body"], "Ready?")
