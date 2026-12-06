import re
import threading
import unittest
import urllib.error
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


SENTENCE = ("Благодарим! Данните бяха успешно изпратени за партида: "
            "0000000 с показание на водомер: 196.")
SUCCESS_HTML = f"<html><body><p>{SENTENCE}</p></body></html>"


def _result_vars():
    script = yaml.safe_load((HA / "scripts.yaml").read_text(encoding="utf-8"))
    for step in script["vik_self_report"]["sequence"]:
        if "variables" in step:
            return step["variables"]
    raise AssertionError("no variables step")


def evaluate(status, content):
    env = jinja2.Environment()
    env.filters["regex_findall"] = lambda value, find: re.findall(find, value)
    resp = {"status": status, "content": content}
    return {name: env.from_string(tpl).render(resp=resp).strip()
            for name, tpl in _result_vars().items()}


class _ResponseHandler(BaseHTTPRequestHandler):
    status = 200
    body = b""

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(type(self).status)
        self.end_headers()
        self.wfile.write(type(self).body)

    def log_message(self, *args):
        pass


def fetch(status, body):
    _ResponseHandler.status = status
    _ResponseHandler.body = body.encode("utf-8")
    server = HTTPServer(("127.0.0.1", 0), _ResponseHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}/", data=b"x=1", method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as err:
            return err.code, err.read().decode("utf-8")
    finally:
        server.shutdown()
        server.server_close()


class ResponseCheckTest(unittest.TestCase):
    def test_success_page_recognised(self):
        out = evaluate(*fetch(200, SUCCESS_HTML))
        self.assertEqual(out["ok"], "True")
        self.assertEqual(out["sentence"], SENTENCE)

    def test_200_without_sentence_is_failure(self):
        out = evaluate(*fetch(200, "<html><body>Грешка</body></html>"))
        self.assertEqual(out["ok"], "False")
        self.assertEqual(out["sentence"], "")

    def test_500_is_failure_even_with_text(self):
        self.assertEqual(evaluate(*fetch(500, "<html></html>"))["ok"], "False")
        self.assertEqual(evaluate(*fetch(500, SUCCESS_HTML))["ok"], "False")

    def test_words_without_full_sentence_is_success_with_empty_sentence(self):
        out = evaluate(200, "<p>Данните бяха успешно изпратени.</p>")
        self.assertEqual(out["ok"], "True")
        self.assertEqual(out["sentence"], "")

    def test_sentence_limited_to_one_element_in_large_page(self):
        page = ("<html><body><span>Благодарим!</span>" + "<div>текст</div>" * 50
                + f"<p>{SENTENCE}</p><p>показание на водомер: 5.</p></body></html>")
        out = evaluate(*fetch(200, page))
        self.assertEqual(out["ok"], "True")
        self.assertEqual(out["sentence"], SENTENCE)


def _walk(steps):
    for step in steps:
        yield step
        for key in ("then", "else", "sequence"):
            if key in step:
                yield from _walk(step[key])


class HelperGatingTest(unittest.TestCase):
    def setUp(self):
        script = yaml.safe_load((HA / "scripts.yaml").read_text(encoding="utf-8"))
        self.seq = script["vik_self_report"]["sequence"]

    def _setters(self, steps):
        return [s for s in _walk(steps) if s.get("action") == "input_number.set_value"]

    def test_helper_updated_only_in_ok_branch(self):
        gates = [s for s in self.seq if "if" in s
                 and s["if"][0].get("value_template") == "{{ ok }}"]
        self.assertEqual(len(gates), 1)
        gate = gates[0]
        then_setters = self._setters(gate["then"])
        self.assertEqual(len(then_setters), 1)
        self.assertEqual(then_setters[0]["target"]["entity_id"], "input_number.vik_last_reading")
        self.assertEqual(self._setters(gate.get("else", [])), [])
        self.assertEqual(len(self._setters(self.seq)), 1)

    def test_failure_notification_mentions_status_and_uncertainty(self):
        gate = next(s for s in self.seq if "if" in s
                    and s["if"][0].get("value_template") == "{{ ok }}")
        message = gate["else"][0]["data"]["message"]
        self.assertIn("resp.status", message)
        self.assertIn("ВЕРОЯТНО НЕ Е ПРИЕТ", message)


def _result_setters():
    """input_text.set_value стъпките на трите клона: no_response, ok, failure."""
    script = yaml.safe_load((HA / "scripts.yaml").read_text(encoding="utf-8"))
    seq = script["vik_self_report"]["sequence"]
    no_response = next(s for s in seq if "if" in s
                       and s["if"][0].get("value_template") == "{{ resp is not defined }}")
    gate = next(s for s in seq if "if" in s and s["if"][0].get("value_template") == "{{ ok }}")

    def setters(steps):
        return [s for s in _walk(steps) if s.get("action") == "input_text.set_value"]

    found = {"no_response": setters(no_response["then"]),
             "ok": setters(gate["then"]),
             "failure": setters(gate["else"])}
    for name, steps in found.items():
        assert len(steps) == 1, name
    return {name: steps[0] for name, steps in found.items()}


def render_result(branch, reading=196, sentence="", status=200):
    step = _result_setters()[branch]
    return jinja2.Environment().from_string(step["data"]["value"]).render(
        reading=reading, sentence=sentence, resp={"status": status}).strip()


class ResultHelperTest(unittest.TestCase):
    def test_setters_target_helper_after_notification(self):
        script = yaml.safe_load((HA / "scripts.yaml").read_text(encoding="utf-8"))
        seq = script["vik_self_report"]["sequence"]
        gate = next(s for s in seq if "if" in s and s["if"][0].get("value_template") == "{{ ok }}")
        no_response = next(s for s in seq if "if" in s
                           and s["if"][0].get("value_template") == "{{ resp is not defined }}")
        for steps in (no_response["then"], gate["then"], gate["else"]):
            index = next(i for i, s in enumerate(steps) if s.get("action") == "input_text.set_value")
            self.assertEqual(steps[index - 1]["action"], "persistent_notification.create")
        for step in _result_setters().values():
            self.assertEqual(step["target"]["entity_id"], "input_text.vik_last_result")
        self.assertEqual(no_response["then"][-1], {"stop": "Няма отговор от сайта", "error": True})

    def test_no_response_value(self):
        self.assertEqual(render_result("no_response", reading="196.0"),
                         "⚠️ Няма отговор от сайта за показание 196. Провери ръчно дали е прието.")

    def test_success_value_uses_site_sentence_or_fallback(self):
        self.assertEqual(render_result("ok", sentence=SENTENCE), "✅ " + SENTENCE)
        self.assertEqual(render_result("ok", reading=42),
                         "✅ Показание 42 - сайтът потвърди, че данните са изпратени успешно.")

    def test_failure_value(self):
        self.assertEqual(render_result("failure", status=503),
                         "❌ Отчетът за 196 ВЕРОЯТНО НЕ Е ПРИЕТ (HTTP 503). Провери ръчно на сайта на ВиК.")

    def test_values_never_exceed_255(self):
        long_sentence = "Благодарим! " + "я" * 600
        for branch in ("no_response", "ok", "failure"):
            for reading in (0, 99999999):
                out = render_result(branch, reading=reading, sentence=long_sentence, status=200)
                self.assertLessEqual(len(out), 255, branch)
        self.assertEqual(len(render_result("ok", sentence=long_sentence)), 255)

    def test_helper_and_card_definitions(self):
        helper = yaml.safe_load((HA / "input_text.yaml").read_text(encoding="utf-8"))["vik_last_result"]
        self.assertEqual((helper["min"], helper["max"], helper["mode"]), (0, 255, "text"))
        self.assertEqual(helper["icon"], "mdi:message-text")
        card = yaml.safe_load((HA / "dashboard-card.yaml").read_text(encoding="utf-8"))
        self.assertEqual(card["type"], "vertical-stack")
        self.assertEqual([c["type"] for c in card["cards"]],
                         ["tile", "tile", "markdown", "history-graph"])
        self.assertEqual(card["cards"][1]["tap_action"], {"action": "more-info"})
        self.assertIn("input_text.vik_last_result", card["cards"][2]["content"])
        self.assertIn("⏳ Изпраща се…", card["cards"][2]["content"])


if __name__ == "__main__":
    unittest.main()


class _SecretLoader(yaml.SafeLoader):
    pass


_SecretLoader.add_constructor("!secret", lambda loader, node: "!secret " + loader.construct_scalar(node))


def _load(path):
    return yaml.load(path.read_text(encoding="utf-8"), Loader=_SecretLoader)


class PackageTest(unittest.TestCase):
    """ha/packages/vik_pernik.yaml трябва да съвпада с отделните файлове в ha/."""

    def test_package_matches_separate_files(self):
        package = _load(HA / "packages" / "vik_pernik.yaml")
        expected = {
            "input_number": _load(HA / "input_number.yaml"),
            "input_text": _load(HA / "input_text.yaml"),
            "rest_command": _load(HA / "rest_command.yaml"),
            "script": _load(HA / "scripts.yaml"),
        }
        self.assertEqual(package, expected)

    def test_package_has_no_personal_data(self):
        text = (HA / "packages" / "vik_pernik.yaml").read_text(encoding="utf-8")
        self.assertIn("!secret vik_payload", text)
        self.assertNotIn("custUid=", text)
