# External research sweep — 2026-12-25 (Phase One)

Purpose: ground the mission's implementation work in current authoritative
sources, and record what each source actually says versus what we chose to
build. All fetches are from the live public web; paid content was not
accessed. Companion availability record: `research/books-registry.json`
(updated below).

## What was inspected, and the decision each informed

### 1. Temporal — durable execution semantics
Source: docs.temporal.io (Python SDK pages, fetched 2026-12-25).
Verified claims:
- Workflow code runs in a sandbox that *raises on known non-deterministic
  calls* (e.g. reading the system clock) — determinism is enforced, not
  requested. Side-effecting work is quarantined into Activities.
- Activities take explicit deadline parameters (`schedule_to_close_timeout`).
- Workers poll task queues: orchestration is decoupled from execution.

Decision: our `harness/` already enforces determinism via the TickClock and
event-sourced replay; the *missing* piece at Temporal's level of maturity
is a dead-letter lane for exhausted work (gap register G-03). Temporal's
quarantine of side effects into Activities maps to our gauntlet; we teach
that mapping in Module 07 rather than adopt Temporal itself (no framework
dependency is a stated product constraint).

### 2. Google SRE — alerting and error budgets
Source: sre.google/books (the two free books' chapters, summarized from
the linked pages).
Verified claims:
- Alert on *symptoms* (user-visible degradation), not causes; the four
  golden signals: latency, traffic, errors, saturation.
- Multi-window multi-burn-rate alerts: page only when burn rate exceeds a
  threshold in BOTH a long window (sustained) and a short window (current);
  canonical triples (1h/5m @14.4), (6h/30m @6), (3d/6h @1).
- Error-budget policy: budget exhausted -> feature work stops, reliability
  work takes priority.

Decision: Module 10's SLO section teaches single-window budgets (Lab 19).
We will NOT implement multi-window alerting (no live time-series in a
teaching repo) but will reference the canonical table as the production
destination in the lesson. Already-aligned: our SLO simulator's burn
verdicts.

### 3. AWS Builders' Library — timeouts/retries page returned 404 on fetch
The canonical "Timeouts, retries and backoff with jitter" essay could not
be re-fetched (404 at fetch time). Our retry module already implements
exponential backoff with full-jitter (documented in Module 07 / lab-07 and
tests); no new claim is introduced from this source this pass. Recorded
honestly: SOURCE_UNAVAILABLE_TODAY (was a primary source in earlier
research passes; retry rules unchanged because nothing new was verified).

### 4. OpenAI Agents SDK — runtime primitive map
Source: openai.github.io/openai-agents-python (fetched 2026-12-25).
Verified claims:
- Primitives: agents (loop + instructions + tools), handoffs, guardrails
  (input/output validation, fail-fast, parallel with execution), tracing
  (traces + spans, pluggable processors).
- Sessions: persistent memory layer; multiple storage backends.
- Guidance: use the SDK when the runtime should manage turns; use the raw
  Responses API when you want to own the loop yourself.
Decision: confirms our architecture-first teaching stance (build the loop
first, meet the SDK as a destination). No code changes; the mapping table
(handoffs->Module 11, guardrails->Module 08, sessions->Module 05,
tracing->Module 10) is already in implementation-refs.json.

### 5. MCP — protocol architecture (spec version 2026-07-28)
Source: modelcontextprotocol.io architecture page (fetched 2026-12-25).
Verified claims (rich detail captured):
- JSON-RPC 2.0 data layer + stdio/streamable-HTTP transport layer.
- Statelessness: every request carries protocol version + capabilities in
  `_meta`; `server/discover` handshake returns supportedVersions +
  capabilities (tools/resources/prompts, listChanged flags).
- Tools have name/title/description/inputSchema; `tools/list` and
  `tools/call` methods; results are `content` arrays (text/image/audio/
  resource types) with optional `structuredContent`.
- Change notifications are opt-in via `subscriptions/listen` + ack +
  subscription-id-tagged notifications.
Decision: gap register G-11 is now upgraded to actionable — a *reference
implementation of the protocol shape* (in-process, no network) is possible
with verified specifics: discover handshake, tools/list, tools/call, error
taxonomy. Honest label: teaching reference of the 2026-07-28 protocol
shape, not a certified client.

### 6. OWASP Top 10 for LLM Applications 2025
Source: genai.owasp.org returned 403 to this environment; the list below is
assembled from multiple public search results quoting OWASP's own category
pages (cross-checked across three independent summaries; consistent).
The 2025 list: LLM01 Prompt Injection; LLM02 Sensitive Information
Disclosure; LLM03 Supply Chain; LLM04 Data and Model Poisoning; LLM05
Improper Output Handling; LLM06 Excessive Agency; LLM07 System Prompt
Leakage; LLM08 Vector and Embedding Weaknesses; LLM09 (overreliance/
misinformation family); LLM10 Unbounded Consumption.
Decision: LLM02 (sensitive disclosure), LLM05 (improper output handling)
and LLM10 (unbounded consumption) map directly onto gap-register items
G-06 (redaction), G-03/G-05 (bounded execution), and Module 08 coverage
already present. We cite the category names (facts of the list) with
attribution; paraphrase only.

### 7. Two additional O'Reilly books (verified metadata only)
- *AI Engineering* (ISBN 9781098166298) — Chip Huyen; confirmed real,
  widely read (author's own site). Text not accessed.
- *Evals for AI Engineers* (ISBN 9798341660717) — Shreya Shankar and
  Hamel Husain; confirmed real. Text not accessed.
Both recorded as SOURCE_UNAVAILABLE (paywalled, no excerpts provided),
consistent with the standing no-scraping policy; used only as topical
corroboration for our evaluation-workstream direction (Module 09/14
already cover eval methodology from verified primary sources).

## Net effect on the plan (priority adjustments)

- G-11 (MCP reference) moves from "if budget allows" to **P2** — the spec
  details needed for a faithful protocol-shape reference are now verified.
- G-03 (dead letter), G-06 (redaction) confirmed as the durability/security
  anchors; OWASP 2025 categories give them a citable external mapping.
- No change to the rest of the register; every other finding stands as
  verified in `research/gap-register.json`.
