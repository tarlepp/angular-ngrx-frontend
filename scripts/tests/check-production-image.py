#!/usr/bin/env python3
"""
Production Image Header Check Tests

Usage:
  make test-production-image

Details:
  Tests scripts/check-production-image.py with made-up responses, so neither
  Docker nor the network is used. Use make check-production-image to check a
  real image.

Callers:
  Makefile targets test-production-image and test-scripts.
"""

import base64
import hashlib
import importlib.util
from pathlib import Path
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "check-production-image.py"
SPEC = importlib.util.spec_from_file_location("check_production_image", SCRIPT)
assert SPEC and SPEC.loader
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)

INLINE = "load('main-ABCDEFGH.js')"
HASH = base64.b64encode(hashlib.sha256(INLINE.encode()).digest()).decode()
HTML = (
    '<meta http-equiv="Content-Security-Policy" '
    f"content=\"script-src 'strict-dynamic' 'sha256-{HASH}'\">"
    '<link rel="stylesheet" href="styles-ABCDEFGH.css">'
    f"<script>{INLINE}</script>"
)
CSS = "@font-face{src:url(./media/roboto-latin-400-normal-ABCDEFGH.woff2)}"
HEADERS = {
    **CHECK.SECURITY_HEADERS,
    "Permissions-Policy": "camera=()",
    "Content-Security-Policy": (
        "base-uri 'self'; form-action 'self'; frame-ancestors 'none'; object-src 'none'; "
        "connect-src 'self' https:; font-src 'self'; img-src 'self'; style-src 'self'"
    ),
}


class ProductionImageTest(unittest.TestCase):
    def problems(self, html=HTML, change=None):
        """Check correct responses, after `change(path, headers)` has broken them.

        The status of a response is replaced if `change` returns one.
        """

        def fetch(path, protocol=None):
            if protocol == "http":
                return 301, {"Location": f"https://localhost{path}"}, b""
            headers = {**HEADERS, "Cache-Control": "no-cache"}
            status = 404 if "missing" in path or "00000000" in path else 200
            if "ABCDEFGH" in path:
                headers["Cache-Control"] = CHECK.IMMUTABLE
            if protocol == "https":
                headers["Strict-Transport-Security"] = "max-age=31536000"
            if change:
                status = change(path, headers) or status
            return status, headers, (CSS if path.endswith(".css") else html).encode()

        return CHECK.find_problems(fetch, ["en", "fi"])

    def assert_problem(self, text, **arguments):
        """Expect that the text is in one of the found problems."""
        self.assertIn(text, "\n".join(self.problems(**arguments)))

    def test_expected_responses_have_no_problems(self):
        self.assertEqual([], self.problems())

    def test_each_missing_header_is_reported(self):
        for name in HEADERS:
            with self.subTest(name):
                self.assertTrue(self.problems(change=lambda _, h, n=name: h.pop(n) and None))

    def test_cached_translation_is_reported(self):
        def change(path, headers):
            if path == "/assets/i18n/fi.json":
                headers["Cache-Control"] = CHECK.IMMUTABLE

        self.assert_problem("/assets/i18n/fi.json: Cache-Control", change=change)

    def test_font_that_is_not_cached_is_reported(self):
        def change(path, headers):
            if path.endswith("-ABCDEFGH.woff2"):
                headers["Cache-Control"] = "no-cache"

        self.assert_problem(
            "/media/roboto-latin-400-normal-ABCDEFGH.woff2: Cache-Control", change=change,
        )

    def test_blocked_scripts_are_reported(self):
        self.assert_problem("script number 1", html=HTML.replace("load(", "changed("))
        self.assert_problem("script number 2", html=f"{HTML}<script src='/a.js'></script>")
        self.assert_problem("event handlers", html=f"{HTML}<img onload='a()'>")

    def test_policy_has_to_be_before_scripts(self):
        self.assert_problem("after the first script", html=f"<script></script>{HTML}")
        self.assert_problem("policy is missing", html=HTML.replace("http-equiv", "name"))

    def test_script_policy_in_nginx_is_reported(self):
        def change(_, headers):
            headers["Content-Security-Policy"] += "; default-src 'self'"

        self.assert_problem("default-src policy in nginx", change=change)

    def test_missing_file_has_to_be_an_error(self):
        self.assert_problem(
            "/assets/missing.json: status is 200", change=lambda *_: 200,
        )

    def test_https_rule_is_only_for_https(self):
        def always(_, headers):
            headers["Strict-Transport-Security"] = "max-age=1"

        def never(_, headers):
            headers.pop("Strict-Transport-Security", None)

        self.assert_problem("without an HTTPS proxy", change=always)
        self.assert_problem("missing behind an HTTPS proxy", change=never)


if __name__ == "__main__":
    unittest.main()
