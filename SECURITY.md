# Security Policy

## Scope

This repository is an educational codebase. It includes a reference agent runtime (`harness/`), labs and experiments that may execute Python code in restricted ways, and a static website. Security issues in any of these are in scope.

## Design principles (what this repo promises)

- **No secrets in the repository.** Credentials, tokens and keys never belong in commits. CI uses least-privilege permissions; the evidence registry stores metadata, never credentials.
- **The offline core needs no network.** The default mock-model mode makes zero network calls.
- **Sandboxing claims are honest.** MiniHarness's `sandbox` adapter isolates *workspace file operations* for teaching purposes. It is explicitly **not** an OS-level security boundary; modules 06 and 08 explain why, and what a real sandbox requires. Never run untrusted model output outside a real sandbox.
- **Optional hosted-model adapters are separated** and read credentials from environment variables only — never from files, never committed.

## Reporting a vulnerability

Please do not open public issues for security problems.

1. Use GitHub's **private vulnerability reporting** on this repository (Security → Report a vulnerability), or
2. open a GitHub Security Advisory.

Include: affected file(s)/path, a description of the issue, reproduction steps, and impact. You will receive an acknowledgment; fixes are prioritized and disclosed responsibly.

## Hardening checklist (for contributors running labs on real models)

- Keep tool permissions least-privilege; deny by default.
- Treat every file, web page and tool result the model reads as untrusted input.
- Block outbound network in sandboxes unless a task requires it; never allow both arbitrary shell and network in one tool.
- Human approval gates for writes outside the workspace and for irreversible actions.
- Pin dependencies; CI runs `pip-audit` on the dev environment.
