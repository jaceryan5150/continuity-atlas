"""Portable launcher, isolation and browser transport."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, redirect_stderr, redirect_stdout
import http.client
import io
import json
from pathlib import Path, PureWindowsPath
import sqlite3
import sys
import tempfile
from threading import Event, Thread
import unittest
from unittest.mock import Mock, patch

import console
from desk import server
from projects import project
import start


@contextmanager
def running_server(path, profile=None, **options):
    httpd, key = server(path, profile=profile, **options)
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
            with self.assertRaises(ValueError):
                server(path, profile=profile, inbox=Path(tmp))
            with running_server(path, profile, local_model=True) as (address, key):
                for route, fields, expected in [
                    ("/lane", {"action": "config"}, 200),
                    ("/lane", {"action": "admit", "lane": "investigation"}, 400),
                    ("/lane", {"action": "check", "lane": "investigation", "thread": 1}, 400),
                    ("/lane", {"action": "history", "lane": "operations"}, 400),
                    ("/discovery", None, 404), ("/discovery.js", None, 404), ("/discovery.css", None, 404),
                    ("/discover", {"note": ""}, 404), ("/challenge", {}, 404),
                    ("/watch.js", None, 404), ("/watch.css", None, 404), ("/changes", {}, 404),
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


class DiscoveryTransportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "desk.sqlite3"
        self.model = Mock()
        self.inbox = self.path.parent / "fictional documents"
        self.inbox.mkdir()
        self.tracking = Mock()
        self.tracking.Stale = type("Stale", (ValueError,), {})
        modules = patch.dict(sys.modules, discovery=self.model, tracking=self.tracking)
        modules.start()
        self.addCleanup(modules.stop)
        self.reading = {"note": "", "sources": "a" * 64}
        self.example = {**self.reading, "question": "Which time applies?", "refs": ["d01", "d02"],
                        "challenge": "Check the latest schedule.", "counter": "d03"}

    @staticmethod
    def post(address, key, route, body, **headers):
        conn = http.client.HTTPConnection(*address, timeout=6)
        try:
            conn.request("POST", route, body if isinstance(body, bytes) else json.dumps(body), {
                "Authorization": "Bearer " + key, "Content-Type": "application/json", **headers})
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def test_launcher_requires_explicit_opt_in_and_sample_workspace(self):
        for flags in ([], ["--fresh"], ["--local-model"], ["--fresh", "--local-model"]):
            with patch.object(sys, "argv", ["start.py", *flags]), patch.object(start, "serve") as serve, \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(start.main(), 0)
                self.assertEqual(serve.call_args.kwargs["local_model"], "--local-model" in flags)
                self.assertIsNone(serve.call_args.kwargs["inbox"])
        for flags in (["--project", "studio"], ["--zellij"], ["--tour"], ["--init", "demo"]):
            with patch.object(sys, "argv", ["start.py", "--local-model", *flags]), \
                    redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                start.main()
            self.assertEqual(error.exception.code, 2)
        self.assertFalse(self.model.mock_calls)

    def test_saved_page_never_calls_a_model_and_live_routes_default_off(self):
        self.model.render_discovery.return_value = "Sample only"
        with running_server(self.path) as (address, key):
            conn = http.client.HTTPConnection(*address, timeout=4)
            try:
                conn.request("GET", "/discovery")
                page = conn.getresponse()
                self.assertEqual((page.status, page.read()), (200, b"Sample only"))
            finally:
                conn.close()
            self.model.render_discovery.assert_called_once_with(offline=False)
            config = self.post(address, key, "/lane", {"action": "config"})[1]
            self.assertFalse(config["local_model"])
            self.assertFalse(config["watching"])
            self.assertEqual(self.post(address, key, "/changes", {})[0], 404)
            self.tracking.dispatch.assert_not_called()
            self.assertEqual(self.post(address, key, "/discover", self.reading)[0], 404)
            self.assertEqual(self.post(address, key, "/challenge", self.example)[0], 404)
        self.model.scan.assert_not_called()
        self.model.reconsider.assert_not_called()

    def test_launch_selects_one_existing_inbox_for_sample_browser_only(self):
        folder = str(self.inbox)
        for flags in ([], ["--fresh"], ["--local-model"], ["--fresh", "--local-model"]):
            with patch.object(sys, "argv", ["start.py", "--inbox", folder, *flags]), \
                    patch.object(start, "serve") as serve, redirect_stdout(io.StringIO()):
                self.assertEqual(start.main(), 0)
                options = serve.call_args.kwargs
                self.assertEqual(options["inbox"], self.inbox)
                self.assertEqual(options.get("temporary", False), "--fresh" in flags)
                self.assertEqual(options["local_model"], "--local-model" in flags)
        for flags in ([""], [str(self.inbox / "missing")], [__file__], [folder, "--inbox", folder],
                      [folder, "--project", "studio"], [folder, "--zellij"], [folder, "--tour"],
                      [folder, "--init", "demo", "--lanes", "one", "two"]):
            with patch.object(sys, "argv", ["start.py", "--inbox", *flags]), \
                    redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                start.main()
            self.assertEqual(error.exception.code, 2)
        self.tracking.dispatch.assert_not_called()

    def test_linked_inbox_refused_at_launch_and_after_folder_swap(self):
        with running_server(self.path, inbox=self.inbox) as (address, key):
            moved = self.inbox.rename(self.path.parent / "moved")
            try:
                self.inbox.symlink_to(moved, target_is_directory=True)
            except OSError as error:
                self.skipTest(f"Symlinks unavailable on this host ({error})")
            self.assertEqual(self.post(address, key, "/changes", {"action": "poll"})[0], 422)
            self.tracking.dispatch.assert_not_called()
        with self.assertRaises(ValueError):
            server(self.path, inbox=self.inbox)

    def test_watching_does_not_poll_or_start_a_model_on_page_load(self):
        self.model.render_discovery.return_value = "Sample only"
        with running_server(self.path, inbox=self.inbox, temporary=True, local_model=True) as (address, key):
            config = self.post(address, key, "/lane", {"action": "config"})[1]
            self.assertTrue(config["watching"])
            self.assertNotIn(self.inbox.name, json.dumps(config))
            conn = http.client.HTTPConnection(*address, timeout=4)
            try:
                conn.request("GET", "/discovery")
                page = conn.getresponse()
                self.assertEqual((page.status, page.read()), (200, b"Sample only"))
            finally:
                conn.close()
            self.model.render_discovery.assert_called_once_with(offline=False, watching=True, temporary=True,
                                                               local_model=True)
            self.tracking.dispatch.assert_not_called()
            self.model.scan.assert_not_called()

    def test_changes_requires_session_and_strict_bounded_json_without_paths(self):
        self.tracking.dispatch.return_value = {"changed": False}
        poll = {"action": "poll"}
        with running_server(self.path, inbox=self.inbox) as (address, key):
            self.assertEqual(self.post(address, "bad", "/changes", poll)[0], 403)
            self.assertEqual(self.post(address, key, "/changes", poll, Origin="null")[0], 403)
            for bad in ([], b"bad", b'{"action":"poll","action":"save"}', b'{"number":NaN}', b'"\xff"',
                        {"path": "other"}, {"folder": "other"}, {"inbox": "other"}):
                self.assertEqual(self.post(address, key, "/changes", bad)[0], 422)
            for headers in ({"Content-Type": "text/plain"}, {"Content-Length": "65537"}):
                self.assertEqual(self.post(address, key, "/changes", poll, **headers)[0], 422)
            self.tracking.dispatch.assert_not_called()
            boundary = json.dumps(poll).encode().ljust(65536)
            self.assertEqual(self.post(address, key, "/changes", boundary), (200, {"changed": False}))
            self.tracking.dispatch.assert_called_once_with(self.path, self.inbox, poll)
            self.model.scan.assert_not_called()

    def test_changes_errors_are_sanitized(self):
        with running_server(self.path, inbox=self.inbox) as (address, key):
            for failure, expected in ((self.tracking.Stale, 409), (ValueError, 422),
                                      (OSError, 503), (sqlite3.Error, 503)):
                self.tracking.dispatch.side_effect = failure("Private path")
                status, response = self.post(address, key, "/changes", {"action": "poll"})
                self.assertEqual(status, expected)
                self.assertNotIn("Private path", response["error"])

    def test_bounded_authenticated_inputs_only(self):
        from research import request
        request(self.path, "This unrelated question must stay in the journal")
        self.model.scan.return_value = {"items": []}
        self.model.reconsider.return_value = {"answer": "Unclear"}
        with running_server(self.path, local_model=True) as (address, key):
            self.assertTrue(self.post(address, key, "/lane", {"action": "config"})[1]["local_model"])
            self.assertEqual(self.post(address, "", "/discover", self.reading)[0], 403)
            self.assertEqual(self.post(address, key, "/challenge", self.example, Origin="null")[0], 403)
            for data in (dict(self.reading, note=0), dict(self.reading, note="a" * 801), {"note": "a" * 32769},
                         dict(self.reading, model="other"), {"note": ""}, []):
                self.assertEqual(self.post(address, key, "/discover", data)[0], 400)
            for refs in (["d01"], ["d01", "d01"], [1, 2], ["d01", []], "d01 d02", ["a"] * 5, ["d01", "x" * 9]):
                self.assertEqual(self.post(address, key, "/challenge", dict(self.example, refs=refs))[0], 400)
            for field, size in (("question", 351), ("counter", 9), ("challenge", 801)):
                data = {**self.example, field: "a" * size}
                self.assertEqual(self.post(address, key, "/challenge", data)[0], 400)
            self.model.scan.assert_not_called()
            self.model.reconsider.assert_not_called()
            self.assertEqual(self.post(address, key, "/discover", self.reading), (200, {"items": []}))
            self.assertEqual(self.post(address, key, "/challenge", self.example), (200, {"answer": "Unclear"}))
            self.model.scan.assert_called_once_with(**self.reading)
            self.model.reconsider.assert_called_once_with(**self.example)

    def test_busy_then_unavailable_is_private_and_can_retry(self):
        entered, finish = Event(), Event()

        def wait(note, sources):
            entered.set()
            finish.wait(5)
            raise OSError("Never expose runtime details")

        self.model.scan.side_effect = wait
        with running_server(self.path, local_model=True) as (address, key), ThreadPoolExecutor(1) as pool:
            pending = pool.submit(self.post, address, key, "/discover", dict(self.reading, note="Sample"))
            try:
                self.assertTrue(entered.wait(3))
                self.assertEqual(self.post(address, key, "/challenge", self.example)[0], 409)
                self.model.reconsider.assert_not_called()
            finally:
                finish.set()
            status, response = pending.result()
            self.assertEqual(status, 503)
            self.assertNotIn("Never expose", response["error"])
            self.model.reconsider.side_effect = http.client.HTTPException("Raw Ollama error")
            status, response = self.post(address, key, "/challenge", self.example)
            self.assertEqual(status, 503)
            self.assertNotIn("Raw Ollama", response["error"])
            self.model.reconsider.side_effect = ValueError("Raw result")
            status, response = self.post(address, key, "/challenge", self.example)
            self.assertEqual(status, 422)
            self.assertNotIn("Raw result", response["error"])
            self.model.reconsider.side_effect = None
            self.model.reconsider.return_value = {"answer": "Retry"}
            self.assertEqual(self.post(address, key, "/challenge", self.example)[0], 200)
