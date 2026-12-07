#!/usr/bin/env python3
"""Tests for danny_lite.py — stdlib unittest only. No Ollama, no network needed.
Run:  python3 test_danny.py -v
The Ollama test uses a tiny fake HTTP server on localhost that mimics
Ollama's /api/chat and /api/tags responses.
"""
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import danny_lite as jl  # noqa: E402


class FakeOllama(BaseHTTPRequestHandler):
    def log_message(self, *a):  # silence
        pass

    def do_GET(self):
        if self.path == "/api/tags":
            body = {"models": [{"name": "qwen3:1.7b"}]}
            self._send(body)
        else:
            self.send_error(404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        assert payload.get("model") == "qwen3:1.7b", payload
        assert payload.get("options", {}).get("num_ctx") == 2048, payload
        body = {"message": {"role": "assistant",
                            "content": "<think>thinking</think> Hello, Anas!"}}
        self._send(body)

    def _send(self, body):
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class TestRouter(unittest.TestCase):
    def setUp(self):
        self.r = jl.Router(dry_run=True)

    def test_time_english_and_urdu(self):
        for q in ("time kya hai", "time", "waqt kya hai"):
            handled, reply = self.r.handle(q)
            self.assertTrue(handled, q)
            self.assertIn("Time:", reply)

    def test_date(self):
        handled, reply = self.r.handle("date kya hai")
        self.assertTrue(handled)
        self.assertIn("Date:", reply)

    def test_open_app_allowlist(self):
        handled, reply = self.r.handle("notepad kholo")
        self.assertTrue(handled)
        self.assertIn("dry-run", reply)

    def test_open_app_not_in_allowlist(self):
        handled, reply = self.r.handle("open photoshop")
        self.assertTrue(handled)
        self.assertIn("allow-list me nahi hai", reply)

    def test_open_missing_path(self):
        handled, reply = self.r.handle("file kholo /no/such/file-xyz.txt")
        self.assertTrue(handled)
        self.assertIn("nahi mila", reply)

    def test_open_existing_path(self):
        with tempfile.TemporaryDirectory() as d:
            handled, reply = self.r.handle(f"file kholo {d}")
            self.assertTrue(handled)
            self.assertIn("dry-run", reply)

    def test_list_files(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "notes.txt").write_text("hi")
            handled, reply = self.r.handle(f"list files in {d}")
            self.assertTrue(handled)
            self.assertIn("notes.txt", reply)

    def test_dangerous_run_blocked(self):
        for bad in ("run rm -rf /", "run format C:", "run shutdown"):
            handled, reply = self.r.handle(bad)
            self.assertTrue(handled, bad)
            self.assertIn("blocked", reply)

    def test_unknown_goes_to_model(self):
        handled, _ = self.r.handle("aaj mausam kaisa hai?")
        self.assertFalse(handled)

    def test_exit_word(self):
        handled, reply = self.r.handle("exit")
        self.assertTrue(handled)
        self.assertEqual(reply, "__EXIT__")


class TestOllamaClient(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), FakeOllama)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_chat_strips_think_and_uses_small_ctx(self):
        client = jl.OllamaClient(host=f"http://127.0.0.1:{self.port}", model="qwen3:1.7b")
        self.assertTrue(client.is_up())
        self.assertTrue(client.has_model())
        self.assertEqual(client.chat("hello"), "Hello, Anas!")

    def test_offline_assistant_still_answers_commands(self):
        a = jl.LiteAssistant(use_model=False, dry_run=True)
        self.assertIn("Time:", a.answer("time kya hai"))
        self.assertIn("offline", a.answer("aaj mausam kaisa hai?").lower())

    def test_assistant_with_fake_ollama(self):
        a = jl.LiteAssistant(model="qwen3:1.7b",
                             host=f"http://127.0.0.1:{self.port}", dry_run=True)
        self.assertEqual(a.answer("hello"), "Hello, Anas!")


class TestConfig(unittest.TestCase):
    def test_config_lite_has_small_model(self):
        text = Path(__file__).with_name("config-danny.toml").read_text(encoding="utf-8")
        self.assertIn('"qwen3:1.7b"', text)
        self.assertIn("enabled = false", text)  # telemetry / learning off
        # No heavy model/engine in the *active* config (comments may name them
        # as removed items, so check the setting lines, not the whole file).
        self.assertNotIn('default_model = "zai-org', text)
        self.assertNotIn('default = "vllm"', text)
        self.assertEqual(
            jl.load_config_value(str(Path(__file__).with_name("config-danny.toml")),
                                 "default_model", "X"), "qwen3:1.7b")


class TestV02Urls(unittest.TestCase):
    def test_search_urls(self):
        self.assertEqual(jl.google_search_url("lofi music"),
                         "https://www.google.com/search?q=lofi+music")
        self.assertEqual(jl.youtube_search_url("lofi music"),
                         "https://www.youtube.com/results?search_query=lofi+music")
        self.assertIn("facebook.com/search/top?q=", jl.facebook_search_url("Bilal"))

    def test_gmail_compose_url(self):
        url = jl.gmail_compose_url("ali@example.com", "Hello", "How are you?")
        self.assertIn("mail.google.com/mail/u/0/?", url)
        self.assertIn("to=ali%40example.com", url)
        self.assertIn("su=Hello", url)
        self.assertIn("tf=cm", url)  # modern compose trigger

    def test_whatsapp_url_and_phone(self):
        self.assertEqual(jl.normalise_phone("+92 300 1234567"), "923001234567")
        self.assertEqual(jl.normalise_phone("03001234567"), "923001234567")
        self.assertEqual(jl.normalise_phone("923001234567"), "923001234567")
        url = jl.whatsapp_url("03001234567", "hello Anas")
        self.assertEqual(url, "https://web.whatsapp.com/send?phone=923001234567&text=hello+Anas")

    def test_sendkeys_escape(self):
        self.assertIn("{+}", jl._sendkeys_escape("a+b"))


class TestV02Router(unittest.TestCase):
    def setUp(self):
        self.r = jl.Router(dry_run=True)

    def test_browser_search(self):
        handled, reply = self.r.handle("google search lofi music")
        self.assertTrue(handled)
        self.assertIn("google.com/search?q=lofi+music", reply)
        handled, reply = self.r.handle("youtube search cats")
        self.assertTrue(handled)
        self.assertIn("youtube.com/results?search_query=cats", reply)

    def test_gmail_prefill(self):
        handled, reply = self.r.handle(
            "send email to ali@example.com subject Hello body How are you?")
        self.assertTrue(handled)
        self.assertIn("mail.google.com", reply)
        self.assertIn("Send", reply)  # user presses Send themselves

    def test_whatsapp_prefill(self):
        handled, reply = self.r.handle("whatsapp to 03001234567 hello Anas")
        self.assertTrue(handled)
        self.assertIn("web.whatsapp.com/send?phone=923001234567", reply)
        self.assertIn("Enter dabao", reply)

    def test_whatsapp_send_attempt_is_best_effort(self):
        handled, reply = self.r.handle("whatsapp send to 03001234567 hello")
        self.assertTrue(handled)
        self.assertIn("AUTO-SEND", reply)
        self.assertIn("Risk", reply)

    def test_dictate_and_type_it_dry_run(self):
        handled, reply = self.r.handle("dictate")
        self.assertTrue(handled)
        self.assertIn("dry-run", reply)
        self.assertIn("listen", reply.lower())
        handled, reply = self.r.handle("type hello world")
        self.assertTrue(handled)
        self.assertIn("dry-run", reply)

    def test_type_it_without_dictation(self):
        handled, reply = self.r.handle("type it")
        self.assertTrue(handled)
        self.assertIn("Pehle `dictate` karo", reply)

    def test_premiere_import_dry_run(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "clip1.mp4").write_text("x")
            Path(d, "notes.txt").write_text("x")
            handled, reply = self.r.handle(f"import videos from {d} into premiere")
            self.assertTrue(handled)
            self.assertIn("dry-run", reply)
            self.assertIn("1 videos", reply)

    def test_premiere_jsx_content(self):
        jsx = jl.build_premiere_jsx([r"C:\Videos\clip1.mp4", r"C:\Videos\clip2.mp4"])
        self.assertIn("app.project.importFiles", jsx)
        self.assertIn("createNewSequence", jsx)
        self.assertIn("overwriteClip", jsx)
        self.assertIn("#target premierepro", jsx)

    def test_video_trim_command_builds(self):
        # dry-run: only checks the ffmpeg command is built correctly
        handled, reply = self.r.handle("video trim /tmp/x.mp4 from 00:00:10 for 00:00:30")
        self.assertTrue(handled)
        self.assertIn("ffmpeg", reply)
        self.assertIn("_trimmed.mp4", reply)

    def test_video_trim_without_ffmpeg_says_so(self):
        import unittest.mock as mock
        with mock.patch.object(jl.shutil, "which", return_value=None):
            self.assertIsNone(jl.ffmpeg_cmd_trim("a.mp4", "0", "10", "b.mp4"))
            self.assertIsNone(jl.ffmpeg_cmd_convert("a.mp4", "b.mp4"))

    def test_settings_dry_run(self):
        for q in ("volume up", "brightness down", "remind me in 10 minutes call Ammi",
                  "close notepad", "set alarm"):
            handled, reply = self.r.handle(q)
            self.assertTrue(handled, q)
            self.assertIn("dry-run", reply, q)

    def test_list_videos_only(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "a.mp4").write_text("x")
            Path(d, "b.txt").write_text("x")
            self.assertEqual(len(jl.list_videos(d)), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
