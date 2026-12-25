"""Tests for sensitive-data redaction (G-06) — the OWASP LLM02 control.

Guarantees under test:
  1. shaped secrets (sk-, ghp_, AWS ids, JWTs, Slack, PEM blocks) redact;
  2. credential assignments redact the value, keep the key readable;
  3. prose with secret-shaped *words* is not destroyed (shape-gated);
  4. recursion reaches nested dicts/lists;
  5. allowlisted audit identifiers survive;
  6. redaction is idempotent (double-redaction is a no-op);
  7. the RedactionFilter stamps the log before storage, counts, detaches;
  8. the filter never mutates the caller's data dict.
"""

from __future__ import annotations

from harness.events import EventLog, TickClock
from harness.redaction import (
    REDACTED,
    RedactionFilter,
    redact_data,
    redact_text,
)


def test_shaped_tokens_redact():
    assert redact_text("key sk-abcdefghijklmnopqrst") == f"key {REDACTED}"
    assert redact_text("ghp_abcdefghijklmnopqrstuvwxyz01") == REDACTED
    assert redact_text("creds AKIAIOSFODNN7EXAMPLE here") == f"creds {REDACTED} here"
    jwt = ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
           "eyJzdWIiOiIxMjM0NTY3ODkwIn0."
           "dozjgNry4543nfdLE1Yg0d")
    assert redact_text(f"bearer {jwt}") == f"bearer {REDACTED}"
    assert redact_text("xoxb-1234567890abcdef") == REDACTED


def test_pem_private_block_redacts_whole_block():
    pem = ("-----BEGIN OPENSSH PRIVATE KEY-----\n"
           "b3BlbnNzaC1rZXktdjEAAAAA\n"
           "morebase64data==\n"
           "-----END OPENSSH PRIVATE KEY-----")
    assert redact_text(pem) == REDACTED


def test_assignment_redacts_value_keeps_key():
    assert redact_text("api_key=sk-abcdef1234567890") == f"api_key={REDACTED}"
    assert redact_text("password=hunter2secret") == f"password={REDACTED}"
    assert redact_text("PWD: Sup3rS3cret!") == f"PWD: {REDACTED}"


def test_prose_with_secret_words_survives():
    # shape-gated: no =value after 'token', so the glossary sentence stays
    prose = "the word token: see the glossary"
    assert redact_text(prose) == prose


def test_redaction_recurses_into_structures():
    data = {"outer": {"note": "sk-abcdefghijklmnop1234"},
            "items": ["token=abcdefgh1234", 42, None]}
    cleaned = redact_data(data)
    assert cleaned["outer"]["note"] == REDACTED
    assert cleaned["items"][0] == f"token={REDACTED}"
    assert cleaned["items"][1:] == [42, None]
    # the original dict is untouched (redaction copies, never mutates)
    assert data["outer"]["note"] == "sk-abcdefghijklmnop1234"


def test_allowlist_protects_audit_identifiers():
    text = "task-42 run adhoc@0 with sk-abcdefghijklmnop1234"
    cleaned = redact_text(text)
    assert "task-42" in cleaned and "adhoc@0" in cleaned
    assert "sk-abcdefghijklmnop1234" not in cleaned


def test_idempotent_double_redaction():
    once = redact_text("password=hunter2secret")
    twice = redact_text(once)
    assert once == twice == f"password={REDACTED}"


def test_redaction_filter_stamps_log_and_counts():
    log = EventLog(clock=TickClock(), run_id="t@0")
    filt = RedactionFilter(log)
    log.append("tool_result", content="api_key=sk-abcdefghijklmnop1234")
    log.append("tool_result", content="all clean here")
    stored = log.events("tool_result")
    assert stored[0].data["content"] == f"api_key={REDACTED}"
    assert stored[1].data["content"] == "all clean here"
    assert filt.redactions == 1  # the clean event did not count
    filt.detach()
    log.append("tool_result", content="token=0123456789abcdef")
    assert log.events("tool_result")[2].data["content"] == "token=0123456789abcdef"


def test_filter_does_not_mutate_caller_data():
    log = EventLog(clock=TickClock(), run_id="t@0")
    RedactionFilter(log)
    payload = {"secret": "ghp_abcdefghijklmnopqrstuvwxyz1234567890"}
    log.append("observation", **payload)
    assert payload["secret"] == "ghp_abcdefghijklmnopqrstuvwxyz1234567890"
    assert log.events("observation")[0].data["secret"] == REDACTED


def test_no_secrets_in_text_is_unchanged():
    clean = "report.md written: 42 tokens, 3 turns"
    assert redact_text(clean) == clean
