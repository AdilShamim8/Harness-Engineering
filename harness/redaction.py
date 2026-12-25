"""Sensitive-data redaction at the observability boundary.

The security rule taught in Module 08 — "secrets never in context/logs/
checkpoints unredacted" — needs a mechanism, not a reminder. This module is
that mechanism: a small, dependency-free redactor applied where untrusted
strings cross into *recorded* data (event payloads, tool observations,
checkpoint scratch), so an API key that wandered into a tool result becomes
``[REDACTED:api-key]`` in the log instead of a leaked credential.

Design rules (each tested):

* **Pattern-based, allowlisted.** Three detector families: high-entropy
  tokens shaped like real secrets (``sk-…``, ``ghp_…``, ``AKIA…``, JWTs),
  credential-shaped key/value assignments (``Authorization: Bearer …``,
  ``password=…``, ``api_key=…``), and private-key PEM blocks. An
  ``allowlist`` protects audit-critical tokens (``[REDACTED]`` itself,
  task ids, run ids) from being eaten by over-broad rules — a redactor
  that destroys the audit trail is worse than the leak.
* **Depth-safe.** Redaction walks dicts and lists recursively, not just
  the top level — a secret nested three dicts down must not survive.
* **Idempotent.** Redacting already-redacted text is a no-op, so a
  redaction middleware that runs twice (a real deployment pattern:
  once at the tool boundary, once at the log writer) does not corrupt
  its own output.
* **Honest about limits.** A pattern-based redactor catches *shaped*
  secrets, not secrets with no shape (a raw password like "correct
  horse battery staple" in a sentence is not detectable by form). The
  only structural fix for those: never put them in context at all —
  which is why the module docstring in Module 08 says secrets are
  env-injected and task-scoped. Redaction is defense in depth, not the
  primary wall.

This is the OWASP LLM02 (Sensitive Information Disclosure) control mapped
to code: logs are the widest broadcast channel an agent has; redacting at
the writer is the cheapest place to close it.
"""

from __future__ import annotations

import re

REDACTED = "[REDACTED]"

# Tokens with recognizable secret *shapes* (prefix + base62/hex body).
_SECRET_TOKENS = [
    re.compile(r"\b(sk-[A-Za-z0-9_\-]{16,})\b"),                 # OpenAI-style
    re.compile(r"\b(ghp_[A-Za-z0-9]{20,})\b"),                   # GitHub PAT
    re.compile(r"\b(gho_[A-Za-z0-9]{20,})\b"),                   # GitHub OTP token
    re.compile(r"\b(xox[baprs]-[A-Za-z0-9\-]{10,})\b"),          # Slack tokens
    re.compile(r"\b(AKIA[0-9A-Z]{16})\b"),                       # AWS access key id
    re.compile(r"\b(A3T[A-Z0-9]{16})\b"),                         # AWS alt prefix
    re.compile(r"\b(AIza[0-9A-Za-z_\-]{30,})\b"),                # Google API key
    re.compile(r"\b(eyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{15,}\.[A-Za-z0-9_\-]{10,})\b"),  # JWT
]

# Key=value and header assignments where the VALUE is a secret, whatever
# its shape. The key names carry the meaning; the value gets redacted.
# Every pattern captures (prefix, value) so the prefix survives for
# debugging. The token key/value family additionally constrains the value
# shape (8+ identifier characters) so prose like "the word token: see the
# glossary" is not eaten.
_CREDENTIAL_ASSIGNMENTS = [
    re.compile(r"(?i)\b(authorization\s*[:=]\s*)(\S+(?:\s\S+)*?)(?=[\s\r\n,;]|$)"),
    re.compile(r"(?i)\b((?:password|passwd|pwd)\s*[:=]\s*)(\S+)"),
    re.compile(r"(?i)\b((?:api[_-]?key|secret|token)\s*[:=]\s*)([A-Za-z0-9_\-.\+/]{8,})"),
    re.compile(r"(?i)\b(bearer\s+)(\S{12,})"),
]

# PEM private-key blocks: full structural match, header to footer.
_PEM_PRIVATE = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH |PGP |DSA |ENCRYPTED )?PRIVATE KEY-----.*?"
    r"-----END (?:RSA |EC |OPENSSH |PGP |DSA |ENCRYPTED )?PRIVATE KEY-----",
    re.S)

DEFAULT_ALLOWLIST = (REDACTED, "[REDACTED:", "task-", "adhoc@", "tick-")


def redact_text(text: str, *, allowlist: tuple[str, ...] = DEFAULT_ALLOWLIST) -> str:
    """Redact shaped secrets from one string.

    ``allowlist`` tokens are restored after redaction: the audit-critical
    identifiers a harness records (task ids, run ids, the marker itself)
    must survive the redactor.
    """
    if not isinstance(text, str) or not text:
        return text
    protected: dict[str, str] = {}
    for index, marker in enumerate(allowlist):
        placeholder = f"\x00ALLOW{index}\x00"
        if marker in text:
            protected[marker] = placeholder
            text = text.replace(marker, placeholder)

    for pattern in _SECRET_TOKENS:
        text = pattern.sub(REDACTED, text)
    for pattern in _CREDENTIAL_ASSIGNMENTS:
        text = _redact_assignment(pattern, text)
    text = _PEM_PRIVATE.sub(REDACTED, text)

    for marker, placeholder in protected.items():
        text = text.replace(placeholder, marker)
    return text


def _redact_assignment(pattern: re.Pattern, text: str) -> str:
    """Redact the *value* part of a credential-shaped assignment, keeping
    the key (``password=``, ``Authorization:``) visible for debugging."""
    def replace(match: re.Match) -> str:
        groups = match.groups()
        if len(groups) >= 2 and groups[1]:
            return f"{groups[0]}{REDACTED}"
        return match.group(0)
    return pattern.sub(replace, text)


def redact_data(value, *, allowlist: tuple[str, ...] = DEFAULT_ALLOWLIST):
    """Redact recursively through dicts, lists and nested structures.

    Keys are redacted too when they are secret-shaped *values* under them
    (dict values are where tool observations hide secrets); key *names*
    stay readable for debugging.
    """
    if isinstance(value, str):
        return redact_text(value, allowlist=allowlist)
    if isinstance(value, dict):
        return {key: redact_data(item, allowlist=allowlist)
                for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact_data(item, allowlist=allowlist) for item in value]
    return value


def redact_event_payload(data: dict) -> dict:
    """The event-writer boundary: apply to any event payload before the
    log sees it. Returns a new dict; the caller's data is not mutated."""
    return redact_data(data)


class RedactionFilter:
    """Attach to an :class:`~harness.events.EventLog` so every appended
    event passes through redaction before it is stored or written.

    This is the smallest integration point that closes the leak for the
    whole system: wherever the log goes afterwards (JSONL file, replay,
    a future exporter), the secrets are already gone.
    """

    def __init__(self, log, *, allowlist: tuple[str, ...] = DEFAULT_ALLOWLIST) -> None:
        self.log = log
        self.allowlist = allowlist
        self._original_append = log.append
        self.redactions = 0

        def redacting_append(kind: str, **data) -> object:
            cleaned = redact_event_payload(data)
            if cleaned != data:
                self.redactions += 1
            return self._original_append(kind, **cleaned)

        log.append = redacting_append  # type: ignore[method-assign]

    def detach(self) -> None:
        """Remove the filter (tests, or switching policies mid-run)."""
        self.log.append = self._original_append  # type: ignore[method-assign]
