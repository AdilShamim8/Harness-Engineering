# Quality standards

The checkable rules behind [PHILOSOPHY.md](PHILOSOPHY.md). CI enforces the machine-checkable subset; reviewers enforce the rest. If a rule here is wrong, change it via pull request — do not route around it.

## Content standards

| ID | Rule | Enforced by |
| --- | --- | --- |
| C1 | Every factual claim in lessons either links a [SOURCES.md](../research/SOURCES.md) record or is explicitly marked as an assumption. | review |
| C2 | Every lesson follows the 16-element format: practical problem, objectives, prediction question, first-principles explanation, diagram, runnable example, industry application, failure scenario, debugging exercise, trade-offs, security considerations, common mistakes, interview questions, quiz, references, completion criteria. | `tests/test_links.py` checks structural headings |
| C3 | Synthetic/mock/simulated material is labeled at the point of use, not in a distant disclaimer. | review |
| C4 | Interview items carry a provenance label; original questions never reference a company as asker. | review + `interviews/README.md` convention |
| C5 | Star/fork/popularity numbers always carry a retrieval date. | review |
| C6 | No placeholder text (`TODO`, `XXX`, `【…】`) in committed content. | `tests/test_links.py` |
| C7 | Dead internal links fail the build. | `tests/test_links.py` |

## Code standards

| ID | Rule | Enforced by |
| --- | --- | --- |
| P1 | MiniHarness core imports standard library only. | CI (`ruff` + import-lint in tests) |
| P2 | Every component module ≤ ~200 lines; tests for every component; behavior changes ship with a test. | review + `pytest` |
| P3 | The offline suite makes zero network calls. | CI (suite runs with `no_network` fixture) |
| P4 | Mock-model examples are deterministic: two runs produce identical event logs. | `tests/test_determinism.py` |
| P5 | No secrets, tokens or credentials in committed content; collectors read tokens from environment only. | review + git history convention |
| P6 | Lint (`ruff check .`) and all tests pass on every push to `main`. | CI |

## Data standards

| ID | Rule | Enforced by |
| --- | --- | --- |
| D1 | Registry JSONL records validate against the `SourceRecord` schema; duplicates fail. | `scripts/collectors/validate_registry.py` in CI |
| D2 | Experiment results are committed as raw (per-trial) **and** processed summaries; the report must be regenerable from raw data. | `experiments/` layout + runner check |
| D3 | Anything not executed is labeled **NOT RUN** with reason and reproduction command. | review |
| D4 | Dataset cards document license, version, schema, acquisition, evaluation method and limitations. | card template |

## Web standards

| ID | Rule | Enforced by |
| --- | --- | --- |
| W1 | Pages responsive at 375 px width; no horizontal overflow. | manual check + smoke test |
| W2 | Dark/light themes both meet WCAG AA contrast. | manual check |
| W3 | All navigation and core interactions work keyboard-only. | manual check |
| W4 | No nonfunctional buttons, fake dashboards or placeholder pages. | review |
| W5 | The simulator never executes user-provided code. | design review |

## Definition of done (for any contribution)

1. The change does what its description says, verified by a test or a demonstrable command.
2. Standards above that touch it are green.
3. PROGRESS.md / registry updated if the change affects tracked state.
4. One logical change per commit; pushed history is never rewritten.
