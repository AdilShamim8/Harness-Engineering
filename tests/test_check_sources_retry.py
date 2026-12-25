"""Tests for the arXiv resolution retry semantics in check_sources.py.

A transient network failure must never be reported as a fabricated
citation (UNRESOLVED-FAKE); it is UNRESOLVED-NETWORK — warned, not
failed. This is the regression test for the flaky-API false positive.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_sources import ARXIV_RETRIES, arxiv_resolves  # noqa: E402

OK_FEED = (
    '<?xml version="1.0"?><feed><title>ArXiv Query</title>'
    "<entry><title>Real Paper</title></entry></feed>"
)
EMPTY_FEED = '<?xml version="1.0"?><feed><title>ArXiv Query</title></feed>'


def _fake_urlopen(payload: str):
    """Build an urlopen replacement returning a context manager over payload."""

    class _Response:
        def __init__(self, body: str) -> None:
            self._body = body.encode("utf-8")

        def read(self) -> bytes:
            return self._body

    class _CM:
        def __init__(self, body: str) -> None:
            self._response = _Response(body)

        def __enter__(self) -> "_Response":
            return self._response

        def __exit__(self, *_args) -> None:
            return None

    return lambda _url, timeout=None: _CM(payload)


class ArxivRetrySemantics(unittest.TestCase):
    def test_resolves_with_wellformed_feed(self):
        with mock.patch.object(urllib.request, "urlopen", _fake_urlopen(OK_FEED)):
            resolved, note = arxiv_resolves("2401.07324")
        self.assertTrue(resolved)
        self.assertEqual(note, "ok")

    def test_transient_errors_retried_then_reported_as_network(self):
        # every attempt raises — after ARXIV_RETRIES the verdict is
        # network-exhausted, NOT fabricated
        def always_error(_url, timeout=None):
            raise ConnectionResetError("flaky api")

        with mock.patch.object(urllib.request, "urlopen", always_error):
            resolved, note = arxiv_resolves("2611.28341")
        self.assertFalse(resolved)
        self.assertTrue(note.startswith("network"), note)
        self.assertIn(str(ARXIV_RETRIES), note)

    def test_flake_then_success_resolves(self):
        # first attempt fails, second succeeds -> resolved, no note
        calls = {"n": 0}

        def flaky(_url, timeout=None):
            calls["n"] += 1
            if calls["n"] == 1:
                raise TimeoutError("read timeout")
            return _fake_urlopen(OK_FEED)(_url, timeout)

        with mock.patch.object(urllib.request, "urlopen", flaky):
            resolved, _note = arxiv_resolves("2402.06363")
        self.assertTrue(resolved)
        self.assertEqual(calls["n"], 2)

    def test_api_answered_but_id_absent_is_fake(self):
        with mock.patch.object(urllib.request, "urlopen", _fake_urlopen(EMPTY_FEED)):
            resolved, note = arxiv_resolves("9999.99999")
        self.assertFalse(resolved)
        self.assertEqual(note, "api answered, id not found")

    def test_error_feed_is_fake(self):
        error_feed = (
            '<?xml version="1.0"?><feed><title>ArXiv Query</title>'
            "<entry><title>Error</title></entry></feed>"
        )
        with mock.patch.object(urllib.request, "urlopen", _fake_urlopen(error_feed)):
            resolved, _note = arxiv_resolves("0000.00000")
        self.assertFalse(resolved)


if __name__ == "__main__":
    unittest.main()
