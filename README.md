# API Test Suite — Python, pytest

![API Tests](https://github.com/YuungBuda/api-test-automation/actions/workflows/tests.yml/badge.svg)

Functional, authentication and security tests for a REST API, written in
**Python** with **pytest** and **requests**.

**42 tests · 97% statement coverage · Python 3.10–3.12 in CI**

---

## Why this repository exists

Most API test examples assert `200 OK` and stop there. This suite covers the
four things that actually break in production: **behaviour** (CRUD and
validation), **authorisation** (who is allowed to call what), **input
handling** (malformed, hostile and edge-case payloads) and **response
hardening** (security headers, no internal detail in errors).

It is fully self-contained: the API under test is included in the repository
and started on a free port, so the suite runs offline and is reproducible
anywhere.

## Project structure

```
.
├── app/
│   └── main.py               # the API under test (Flask, in-memory store)
├── tests/
│   ├── conftest.py           # live-server and client fixtures
│   ├── api_client.py         # thin HTTP client shared by the specs
│   ├── test_health.py        # 2 tests
│   ├── test_auth.py          # 13 tests
│   ├── test_items.py         # 19 tests
│   └── test_security.py      # 8 tests
├── pytest.ini
├── requirements.txt
└── .github/workflows/tests.yml
```

## What is covered

| Area | Assertions |
|---|---|
| Health & routing | service responds, unknown routes return JSON 404 |
| Authentication | login returns a token, wrong password rejected, missing body rejected |
| Authorisation | every protected endpoint returns 401 without a token; malformed `Authorization` headers rejected |
| CRUD | create/read/list/delete, name trimming, zero price, missing resources return 404 |
| Validation | 11 invalid payload shapes rejected with 400 instead of 500 |
| Security headers | `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control` present on success **and** error responses |
| Information leakage | error bodies contain no traceback, file paths or framework internals |
| Injection | SQL and XSS payloads are stored and returned as plain data, never executed or reflected as HTML |
| Protocol handling | malformed JSON returns 400, unsupported methods return 405 |

## Design decisions

- **The API is part of the repository.** A test suite that depends on a public
  sandbox breaks when the sandbox changes. This one starts its own target on a
  free port and talks to it over real HTTP, so the same assertions run locally
  and in CI.
- **Fixtures, not setup code.** `api` gives an unauthenticated client,
  `auth_api` gives one that already holds a bearer token. Specs stay readable.
- **Tests are independent of order.** Nothing asserts an absolute count of
  stored records, so any test can run alone or in parallel.
- **Negative cases are first class.** Eleven invalid payloads and four
  malformed auth headers are parameterised, which is where real defects hide.
- **Security is tested, not assumed.** Header presence, information leakage and
  injection handling are asserted explicitly rather than left to review.

## Running locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest
```

Coverage is configured in `pytest.ini` and printed after every run.

## Continuous integration

`.github/workflows/tests.yml` runs the suite on every push and pull request
across **Python 3.10, 3.11 and 3.12**, uploading the coverage report as an
artifact.

## Notes

The API is intentionally small and in-memory — it exists to be tested, not to
be deployed. The value of the repository is the test design, not the service.
