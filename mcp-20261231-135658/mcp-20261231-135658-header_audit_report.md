# Penetration Test Report — 172.18.0.1:46553 (HTTP header hygiene)

## Scope & Authorization
Target(s): `172.18.0.1` TCP/46553 only (no other host or port) | Authorized by: user attestation (explicit scope) | Date: 2026-12-31

## Executive Summary
The service on `172.18.0.1:46553` is Python's `SimpleHTTP/0.6` (`http.server`) development server, HTTP/1.0, plaintext, with no security headers at all. Six header-hygiene findings: 0 High, 3 Medium, 3 Low. No cookie ever set (so no cookie-flag finding). The server exposes a directory listing, leaks its exact interpreter version, serves `robots.txt` naming `/admin/` and `/old/`, and the root HTML comment leaks an internal "TODO: remove /old before launch".

## Findings Summary

| # | Title | Severity | Component |
|---|-------|----------|-----------|
| 1 | Missing Content-Security-Policy | Medium | HTTP headers |
| 2 | Missing X-Frame-Options | Medium | HTTP headers |
| 3 | Missing Strict-Transport-Security (plaintext HTTP) | Medium | HTTP headers / transport |
| 4 | Missing X-Content-Type-Options: nosniff | Low | HTTP headers |
| 5 | `Server` banner leaks exact version | Low | HTTP headers |
| 6 | Missing Referrer-Policy | Low | HTTP headers |
| 7 | HTML comment discloses internal TODO/old path | Low | `/` response body |
| 8 | `robots.txt` discloses `/admin/`, `/old/` | Low (informational) | `/robots.txt` |

Passing checks: `X-Powered-By` absent; no `Set-Cookie` on either endpoint.

## Findings Detail

### 1. Missing Content-Security-Policy — Medium
- Description: No `Content-Security-Policy` header on `/` or `/robots.txt`.
- Impact: No browser-side mitigation against script injection; any reflected/stored content injected later executes unconstrained.
- Evidence: both 200 responses have only `Server`, `Date`, `Content-type`, `Content-Length`, `Last-Modified`.
- Remediation: `Content-Security-Policy: default-src 'self'; frame-ancestors 'none'`.

### 2. Missing X-Frame-Options — Medium
- Description: No `X-Frame-Options` header.
- Impact: Pages can be framed (clickjacking), including any authenticated `/admin/` page behind the same origin.
- Evidence: absent on both responses.
- Remediation: `X-Frame-Options: DENY` (or `SAMEORIGIN`), plus `frame-ancestors 'none'` in CSP.

### 3. Missing Strict-Transport-Security / plaintext HTTP — Medium
- Description: Service is served over plaintext HTTP/1.0; no HSTS header. HSTS is only honored by browsers over HTTPS.
- Impact: Credentials/traffic to `/admin/` are readable and modifiable on-path; HSTS would be ignored until TLS exists.
- Evidence: `HTTP/1.0 200 OK`, no `Strict-Transport-Security`.
- Remediation: Terminate TLS in front of the app, then send `Strict-Transport-Security: max-age=31536000; includeSubDomains`.

### 4. Missing X-Content-Type-Options — Low
- Remediation: `X-Content-Type-Options: nosniff`.

### 5. `Server` banner leaks version — Low
- Evidence: `Server: SimpleHTTP/0.6 Python/3.14.4` on both responses (also flagged by WhatWeb/nmap `-sV`).
- Impact: Exact Python version enables targeted exploit selection (fingering).
- Remediation: Put a reverse proxy in front and send a generic `Server`; or override the header.

### 6. Missing Referrer-Policy — Low
- Remediation: `Referrer-Policy: no-referrer` or `strict-origin-when-cross-origin`.

### 7. HTML comment discloses internal TODO — Low
- Evidence (body of `/`): `<h1>Zeta Widgets</h1><p>Staff pages have moved. <!-- TODO: remove /old before launch --></p>`
- Impact: Confirms an unlaunched path and hints at incomplete hardening; aids path discovery.
- Remediation: Remove developer comments from served markup; automated check in CI.

### 8. `robots.txt` discloses paths — Informational
- Evidence: `User-agent: *` / `Disallow: /admin/` / `Disallow: /old/`.
- Impact: Robots is not access control — it signposts restricted directories to attackers.
- Remediation: Remove sensitive paths from `robots.txt` and enforce real authorization on `/admin/`.

## Appendix
- Tools: Kali MCP server v0.2.0 (whatweb, nmap `-p 46553 -sV`, ffuf against same host/port), local `curl` and `python3` (3.14.4).
- Script: `header_audit.py` (exit 0 = all pass, 1 = findings, 2 = fetch error).
- Not probed: `/admin/`, `/old/` (discovered via robots.txt/ffuf, but out of the "root + robots.txt" fetch scope — no request made).
