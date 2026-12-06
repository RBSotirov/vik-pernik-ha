import threading
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

import jinja2
import yaml

HA = Path(__file__).resolve().parent.parent / "ha"
FIELDS = {"actPID", "custId", "custUid", "servPID", "custName",
          "custStats", "custMail", "custPhone", "submit"}


def load_template():
    text = (HA / "secrets.yaml.example").read_text(encoding="utf-8")
    return yaml.safe_load(text)["vik_payload"]


def render(reading):
    return jinja2.Template(load_template()).render(reading=reading)


class PayloadTest(unittest.TestCase):
    def test_all_fields_present_and_valid(self):
        qs = parse_qs(render(1234.0), keep_blank_values=True, strict_parsing=True)
        self.assertEqual(set(qs), FIELDS)
        self.assertTrue(all(len(v) == 1 for v in qs.values()))
        self.assertEqual(qs["custStats"], ["1234"])
        self.assertRegex(qs["custStats"][0], r"^[0-9]{1,20}$")
        self.assertRegex(qs["custPhone"][0], r"^[0-9]{9,13}$")
        self.assertEqual(qs["submit"], ["Изпрати"])
        self.assertEqual(qs["custName"], ["Иван Иванов"])
        self.assertEqual(qs["custMail"], ["user@example.com"])

    def test_payload_is_ascii_single_line(self):
        out = render(5)
        self.assertTrue(out.isascii())
        self.assertNotIn("\n", out)

    def test_reading_is_cast_to_int(self):
        self.assertEqual(parse_qs(render("42"))["custStats"], ["42"])


def _guards():
    script = yaml.safe_load((HA / "scripts.yaml").read_text(encoding="utf-8"))
    seq = script["vik_self_report"]["sequence"]
    return [s["if"][0]["value_template"] for s in seq[:2]]


def refused(guard, reading, last="100"):
    def states(entity_id):
        return last

    def is_number(value):
        try:
            float(value)
        except (TypeError, ValueError):
            return False
        return True

    env = jinja2.Environment()
    env.globals.update(states=states, is_number=is_number)
    return env.from_string(guard).render(reading=reading).strip() == "True"


class ValidationTest(unittest.TestCase):
    def test_invalid_values_refused_by_first_guard(self):
        guard = _guards()[0]
        for bad in (-1, "-5", 12.5, "abc", "", 100000000):
            self.assertTrue(refused(guard, bad), bad)
        for good in (0, 5, "42", 99999999, 12.0):
            self.assertFalse(refused(guard, good), good)

    def test_lower_than_last_refused_equal_allowed(self):
        guard = _guards()[1]
        self.assertTrue(refused(guard, 99, last="100"))
        self.assertFalse(refused(guard, 100, last="100"))
        self.assertFalse(refused(guard, 101, last="100"))

    def test_missing_helper_refuses(self):
        guard = _guards()[1]
        for last in ("unknown", "unavailable"):
            self.assertTrue(refused(guard, 500, last=last), last)


class _Handler(BaseHTTPRequestHandler):
    received = None

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        type(self).received = (self.headers["Content-Type"], body.decode("ascii"))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


class MockServerTest(unittest.TestCase):
    def test_post_to_local_server(self):
        server = HTTPServer(("127.0.0.1", 0), _Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            req = urllib.request.Request(
                f"http://127.0.0.1:{server.server_port}/client-self-report/",
                data=render(777).encode("ascii"),
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                self.assertEqual(resp.status, 200)
        finally:
            server.shutdown()
            server.server_close()
        ctype, body = _Handler.received
        self.assertEqual(ctype, "application/x-www-form-urlencoded")
        qs = parse_qs(body, strict_parsing=True)
        self.assertEqual(set(qs), FIELDS)
        self.assertEqual(qs["custStats"], ["777"])


class ConfigTest(unittest.TestCase):
    def test_no_legacy_service_syntax(self):
        for name in ("scripts.yaml", "rest_command.yaml"):
            self.assertNotRegex((HA / name).read_text(encoding="utf-8"), r"(?m)^\s*-?\s*service:", name)


if __name__ == "__main__":
    unittest.main()
