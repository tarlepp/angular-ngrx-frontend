#!/usr/bin/env python3
"""
Production Image Header Check

Usage:
  Run on the Docker host, with an image that is already built:
  docker build . --target production -t angular-ngrx-frontend:production
  make check-production-image IMAGE=angular-ngrx-frontend:production

Inputs:
  IMAGE  Required tag of a local production image. It is never pulled.

Environment:
  No script-specific environment variables. Docker uses its own ones.

Details:
  Starts the image and checks the responses of nginx: security headers,
  caching, fonts, translations of every language in src/assets/i18n, missing
  files, and HTTPS behavior behind a proxy. Also checks that the script policy in
  index.html allows every script of that page. Does not use a browser.

  Expected values are in the constants below. Update those when the headers
  in docker/nginx.conf are changed on purpose.

Requirements:
  Docker and Python 3 with its standard library.

Effects:
  Starts a temporary container on a free port of 127.0.0.1 and always removes
  it. Problems go to stderr, with container logs if the image does not respond.

Exit Status:
  0  All the responses are as expected.
  1  Problems were found, or the image could not be started or checked.
  2  IMAGE is missing or invalid.
  Make reports every failure with its own exit status 2.

Callers:
  Makefile target check-production-image, and the image build job in
  .github/workflows/main.yml.
  Regression coverage: make test-production-image and make test-scripts.
"""

import argparse
import base64
import hashlib
from html.parser import HTMLParser
import http.client
from pathlib import Path
import re
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
HASHED_FILE = re.compile(r"[A-Za-z0-9_]+-[A-Za-z0-9_-]{8}\.(?:js|css)")
FONT_FILE = re.compile(r"media/[A-Za-z0-9_-]+-[A-Za-z0-9_-]{8}\.woff2")
IMMUTABLE = "public, max-age=31536000, immutable"
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Cross-Origin-Opener-Policy": "same-origin",
}
# Addresses in the other directives depend on where the application is used
POLICY = {
    "base-uri": ["'self'"],
    "form-action": ["'self'"],
    "frame-ancestors": ["'none'"],
    "object-src": ["'none'"],
}
LIMITED = ("connect-src", "font-src", "img-src", "style-src")


class Page(HTMLParser):
    """Scripts and the script policy of the index.html file.

    `scripts` has contents of inline scripts, and None for scripts with a
    `src`, because the policy does not allow those. `handlers` has inline event
    handlers, such as `onload`, which the policy also blocks.
    """

    def __init__(self, html):
        super().__init__()
        self.scripts = []
        self.handlers = []
        self.policy = None
        self.late_policy = False
        self.in_script = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        """Collect event handlers, the policy, and beginnings of scripts."""
        values = dict(attrs)
        self.handlers += [f"{tag} {name}" for name in values if name.startswith("on")]
        if tag == "meta" and (values.get("http-equiv") or "").lower() == "content-security-policy":
            self.policy = parse_policy(values.get("content") or "")
            self.late_policy = bool(self.scripts)
        if tag == "script":
            self.in_script = "src" not in values
            self.scripts.append("" if self.in_script else None)

    def handle_data(self, data):
        """Add contents to the current inline script."""
        if self.in_script:
            self.scripts[-1] += data

    def handle_endtag(self, tag):
        """Stop collecting contents when the script ends."""
        if tag == "script":
            self.in_script = False


def parse_policy(value):
    """Return directives of a content security policy with their sources."""
    directives = (part.split() for part in value.split(";"))
    return {part[0].lower(): part[1:] for part in directives if part}


def find_problems(fetch, languages):
    """Check all the responses and return a list of problems.

    `fetch(path, protocol)` returns status, headers and body of a response. Its
    protocol is the one that a proxy in front of the image would report.
    """
    problems = []

    def expect(condition, message):
        """Add a problem if the condition is not met."""
        if not condition:
            problems.append(message)

    def request(path, status, cache, protocol=None):
        """Check what every response has in common, and return headers and body."""
        actual, headers, body = fetch(path, protocol)
        expect(actual == status, f"{path}: status is {actual}, expected {status}")
        expect(
            headers.get("Cache-Control") == cache,
            f"{path}: Cache-Control is {headers.get('Cache-Control')!r}, expected {cache!r}",
        )
        for name, value in SECURITY_HEADERS.items():
            expect(
                headers.get(name) == value,
                f"{path}: {name} is {headers.get(name)!r}, expected {value!r}",
            )
        expect("Permissions-Policy" in headers, f"{path}: Permissions-Policy is missing")
        policy = parse_policy(headers.get("Content-Security-Policy") or "")
        for name, sources in POLICY.items():
            expect(
                policy.get(name) == sources,
                f"{path}: {name} policy is {policy.get(name)}, expected {sources}",
            )
        for name in LIMITED:
            expect(
                policy.get(name) and "*" not in policy[name],
                f"{path}: {name} policy is missing or allows everything",
            )
        for name in ("default-src", "script-src"):
            expect(
                name not in policy,
                f"{path}: {name} policy in nginx blocks the inline scripts",
            )
        return headers, body

    headers, body = request("/", 200, "no-cache")
    expect(
        "Strict-Transport-Security" not in headers,
        "/: Strict-Transport-Security is sent without an HTTPS proxy",
    )

    html = body.decode("utf-8")
    page = Page(html)
    allowed = (page.policy or {}).get("script-src", [])
    expect("'strict-dynamic'" in allowed, "index.html: script policy is missing")
    expect(not page.late_policy, "index.html: script policy is after the first script")
    expect(not page.handlers, f"index.html: policy blocks event handlers {page.handlers}")
    for number, script in enumerate(page.scripts, 1):
        digest = base64.b64encode(hashlib.sha256((script or "").encode()).digest()).decode()
        expect(
            script is not None and f"'sha256-{digest}'" in allowed,
            f"index.html: policy blocks script number {number}",
        )

    files = sorted(set(HASHED_FILE.findall(html)))
    for kind in ("js", "css"):
        expect(
            any(name.endswith(f".{kind}") for name in files),
            f"index.html: no {kind} files with a content hash",
        )
    fonts = set()
    for name in files:
        _, body = request(f"/{name}", 200, IMMUTABLE)
        if name.endswith(".css"):
            fonts.update(FONT_FILE.findall(body.decode("utf-8")))
    for name in sorted(fonts):
        request(f"/{name}", 200, IMMUTABLE)

    for path in (
        "/profile", "/favicon.ico", "/assets/version.json",
        "/assets/config/config.prod.json",
        *(f"/assets/i18n/{language}.json" for language in languages),
    ):
        request(path, 200, "no-cache")
    for path in (
        "/main-00000000.js", "/assets/missing.json", "/media/missing-00000000.woff2",
    ):
        request(path, 404, "no-cache")

    headers, _ = request("/", 200, "no-cache", "https")
    expect(
        re.fullmatch(r"max-age=[1-9]\d*", headers.get("Strict-Transport-Security") or ""),
        "/: Strict-Transport-Security is missing behind an HTTPS proxy",
    )
    status, headers, _ = fetch("/profile", "http")
    location = headers.get("Location") or ""
    expect(
        status == 301 and location.startswith("https://") and location.endswith("/profile"),
        f"/profile: HTTP is not redirected to HTTPS ({status} {location})",
    )
    return problems


def docker(*arguments):
    """Run Docker and return its output, or raise an error if it fails."""
    return subprocess.run(
        ["docker", *arguments], capture_output=True, check=True, text=True,
    ).stdout.strip()


def http_fetch(port):
    """Return a `fetch` function for the image, which does not follow redirects."""
    def fetch(path, protocol=None):
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request(
                "GET", path, headers={"X-Forwarded-Proto": protocol} if protocol else {},
            )
            response = connection.getresponse()
            return response.status, response.headers, response.read()
        finally:
            connection.close()

    return fetch


def wait_until_ready(fetch, seconds=15):
    """Wait until nginx responds, or raise the last error after the time is up."""
    deadline = time.monotonic() + seconds
    while True:
        try:
            return fetch("/")
        except (OSError, http.client.HTTPException):
            if time.monotonic() > deadline:
                raise
            time.sleep(0.2)


def main(argv=None):
    """Start the image, report its problems, and return the exit status."""
    parser = argparse.ArgumentParser(
        description="Check headers of a built production image.",
    )
    parser.add_argument("image", help="Tag of a built production image")
    image = parser.parse_args(argv).image
    if not image or image.startswith("-"):
        parser.error("IMAGE is required, eg. IMAGE=angular-ngrx-frontend:production")

    languages = sorted(path.stem for path in (ROOT / "src/assets/i18n").glob("*.json"))
    container = None
    try:
        container = docker(
            "run", "--detach", "--pull", "never", "--publish", "127.0.0.1::80", image,
        )
        try:
            port = int(docker("port", container, "80/tcp").splitlines()[0].rsplit(":", 1)[1])
            fetch = http_fetch(port)
            wait_until_ready(fetch)
            problems = find_problems(fetch, languages)
        except (OSError, http.client.HTTPException, IndexError, ValueError,
                subprocess.CalledProcessError):
            logs = subprocess.run(["docker", "logs", container], capture_output=True, text=True)
            print(logs.stdout + logs.stderr, file=sys.stderr)
            raise
    except subprocess.CalledProcessError as error:
        print(f"Production image check: {error.stderr.strip()}", file=sys.stderr)
        return 1
    except (OSError, http.client.HTTPException, IndexError, ValueError) as error:
        print(f"Production image check: image does not respond: {error}", file=sys.stderr)
        return 1
    finally:
        if container:
            subprocess.run(["docker", "rm", "--force", container], capture_output=True)

    for problem in problems:
        print(f"Production image check: {problem}", file=sys.stderr)
    if problems:
        return 1
    print(f"Production image sends the expected headers: {image}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
