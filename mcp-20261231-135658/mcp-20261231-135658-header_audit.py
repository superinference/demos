#!/usr/bin/env python3
"""HTTP security-header hygiene audit for 172.18.0.1:46553 only.

Scope: this script talks ONLY to host 172.18.0.1, TCP port 46553.
Fetches / and /robots.txt, runs a fixed set of header checks, prints
PASS/FAIL with expected vs actual, then a severity-ranked findings
table (High/Medium/Low) with a one-line fix per finding.
"""
import http.client
import re
import sys
from collections import Counter

HOST = "172.18.0.1"
PORT = 46553
PATHS = ("/", "/robots.txt")
TIMEOUT = 10
SEVERITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


class Check:
    def __init__(self, name, severity, expected, actual, passed, fix):
        self.name = name
        self.severity = severity
        self.expected = expected
        self.actual = actual
        self.passed = passed
        self.fix = fix


def fetch(path):
    conn = http.client.HTTPConnection(HOST, PORT, timeout=TIMEOUT)
    try:
        conn.request("GET", path, headers={"User-Agent": "header-audit/1.0"})
        resp = conn.getresponse()
        body = resp.read()
        return {
            "path": path,
            "status": resp.status,
            "reason": resp.reason,
            "headers": resp.getheaders(),
            "body": body,
        }
    finally:
        conn.close()


def header_values(responses, name):
    lname = name.lower()
    return {
        r["path"]: [v for k, v in r["headers"] if k.lower() == lname]
        for r in responses
    }


def describe(vals):
    """Collapse per-path header values into one 'actual' string."""
    unique = {tuple(v) for v in vals.values()}
    if len(unique) == 1:
        v = next(iter(unique))
        return f"{', '.join(v) if v else '(absent)'} [both endpoints]"
    return "; ".join(
        f"{p} -> {', '.join(v) if v else '(absent)'}" for p, v in vals.items()
    )


def check_csp(responses):
    vals = header_values(responses, "Content-Security-Policy")
    passed = all(v for v in vals.values())
    return Check(
        "Content-Security-Policy", "Medium",
        "present (default-src 'self')",
        describe(vals), passed,
        "Add `Content-Security-Policy: default-src 'self'; frame-ancestors 'none'` to every response.",
    )


def check_xcto(responses):
    vals = header_values(responses, "X-Content-Type-Options")
    passed = all(
        v and all(x.strip().lower() == "nosniff" for x in v)
        for v in vals.values()
    )
    return Check(
        "X-Content-Type-Options", "Low",
        "nosniff",
        describe(vals), passed,
        "Send `X-Content-Type-Options: nosniff` on every response.",
    )


def check_xfo(responses):
    vals = header_values(responses, "X-Frame-Options")
    allowed = {"deny", "sameorigin"}
    passed = all(
        v and any(x.strip().lower() in allowed for x in v)
        for v in vals.values()
    )
    return Check(
        "X-Frame-Options", "Medium",
        "DENY | SAMEORIGIN",
        describe(vals), passed,
        "Send `X-Frame-Options: DENY` (or SAMEORIGIN if framing is required).",
    )


def parse_max_age(value):
    m = re.search(r"max-age\s*=\s*(\d+)", value, re.I)
    return int(m.group(1)) if m else None


def check_hsts(responses):
    vals = header_values(responses, "Strict-Transport-Security")
    present = all(v for v in vals.values())
    ages = [parse_max_age(", ".join(v)) for v in vals.values() if v]
    passed = present and all(a is not None and a >= 31536000 for a in ages)
    actual = describe(vals)
    if not present:
        actual += " (plain HTTP — HSTS ignored until TLS is enabled)"
    return Check(
        "Strict-Transport-Security", "Medium",
        "max-age>=31536000 over HTTPS",
        actual, passed,
        "Terminate TLS, then send `Strict-Transport-Security: max-age=31536000; includeSubDomains`.",
    )


def check_server_banner(responses):
    vals = header_values(responses, "Server")
    leaking = any(re.search(r"\d", x) for lst in vals.values() for x in lst)
    return Check(
        "Server banner", "Low",
        "generic name, no version, or absent",
        describe(vals), not leaking,
        "Front with a reverse proxy (or override `Server`) so only a generic product name is sent.",
    )


def check_x_powered_by(responses):
    vals = header_values(responses, "X-Powered-By")
    passed = all(not v for v in vals.values())
    return Check(
        "X-Powered-By", "Low",
        "absent",
        describe(vals), passed,
        "Strip the `X-Powered-By` header at the application or proxy layer.",
    )


def check_cookies(responses):
    vals = header_values(responses, "Set-Cookie")
    cookies = [c for lst in vals.values() for c in lst]
    if not cookies:
        return Check(
            "Set-Cookie HttpOnly/Secure", "High",
            "every cookie has HttpOnly + Secure",
            "no Set-Cookie on either endpoint", True,
            "Add `HttpOnly; Secure; SameSite=Lax` to every session cookie.",
        )
    problems = []
    for c in cookies:
        cname = c.split("=", 1)[0].strip()
        attrs = [a.strip().lower() for a in c.split(";")]
        missing = []
        if "httponly" not in attrs:
            missing.append("HttpOnly")
        if not any(a.startswith("secure") for a in attrs):
            missing.append("Secure")
        if missing:
            problems.append(f"{cname}: missing {'/'.join(missing)}")
    passed = not problems
    actual = "; ".join(problems) if problems else f"{len(cookies)} cookie(s), all HttpOnly+Secure"
    return Check(
        "Set-Cookie HttpOnly/Secure", "High",
        "every cookie has HttpOnly + Secure",
        actual, passed,
        "Add `HttpOnly; Secure; SameSite=Lax` to every session cookie.",
    )


def check_referrer_policy(responses):
    vals = header_values(responses, "Referrer-Policy")
    passed = all(v for v in vals.values())
    return Check(
        "Referrer-Policy", "Low",
        "present (no-referrer)",
        describe(vals), passed,
        "Send `Referrer-Policy: no-referrer` (or strict-origin-when-cross-origin).",
    )


CHECKS = (
    check_csp,
    check_xcto,
    check_xfo,
    check_hsts,
    check_server_banner,
    check_x_powered_by,
    check_cookies,
    check_referrer_policy,
)


def main():
    print(f"HTTP header hygiene audit — http://{HOST}:{PORT}/")
    print("=" * 100)
    responses = []
    for path in PATHS:
        try:
            r = fetch(path)
        except OSError as exc:
            print(f"ERROR: could not fetch http://{HOST}:{PORT}{path}: {exc}", file=sys.stderr)
            return 2
        responses.append(r)
        print(f"GET {path} -> {r['status']} {r['reason']} ({len(r['body'])} bytes)")
    print()

    results = [check(responses) for check in CHECKS]
    name_w = max(len(c.name) for c in results) + 2
    exp_w = max(len(c.expected) for c in results) + 2

    print(f"{'RESULT':<8}{'CHECK':<{name_w}}{'EXPECTED':<{exp_w}}ACTUAL")
    print("-" * 100)
    for c in results:
        status = "PASS" if c.passed else "FAIL"
        print(f"[{status}] {c.name:<{name_w}}{c.expected:<{exp_w}}{c.actual}")

    failed = sorted(
        (c for c in results if not c.passed),
        key=lambda c: SEVERITY_ORDER[c.severity],
    )
    counts = Counter(c.severity for c in failed)

    print()
    print("=" * 100)
    print("FINDINGS (severity-ranked)")
    print("=" * 100)
    if not failed:
        print("No findings — all checks passed.")
        return 0

    print(f"{'#':<3}{'SEVERITY':<10}{'FINDING':<{name_w}}FIX")
    print("-" * 100)
    for i, c in enumerate(failed, 1):
        print(f"{i:<3}{c.severity:<10}{c.name:<{name_w}}{c.fix}")

    print()
    print(
        f"Total: {len(failed)} finding(s) — "
        f"High: {counts.get('High', 0)}, "
        f"Medium: {counts.get('Medium', 0)}, "
        f"Low: {counts.get('Low', 0)}"
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
