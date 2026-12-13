# Lab 07 — Retry handling and timeout recovery

**Module:** [07 — Planning and orchestration](../../chapters/module-07/README.md) · **Level:** 2 · **Effort:** ~3 h

## Problem statement

Tools fail. Some failures are transient (rate limits, blips) and deserve retries with backoff; some are permanent (bad arguments) and deserve a model-actionable message; and some operations must **never** be blindly retried (non-idempotent: emails, charges). You will build the retry gauntlet and an idempotency-key mechanism that makes a *non-idempotent* operation safely retryable.

## Setup

```bash
pytest labs/lab-07-retry-timeout-recovery/test_solution.py
```

Work in `solution/retry_lab.py` using `harness.retry.RetryController` and `FlakyOperation`.

## Learner tasks

1. Run a flaky operation (fails twice, then succeeds) through `with_retries` — record the attempts and outcome.
2. Run the same through a **non-idempotent** wrapper — verify it gets exactly one attempt and a `not retryable` outcome.
3. `with_idempotency_key(send, key, state)`: before executing, check `state` for the key; if present, return the recorded result (dedupe); if absent, execute and record. Now a timeout-retry of the same key cannot double-send.
4. `classify(error) -> "transient" | "permanent"`: 429/timeout → transient; ValueError/schema → permanent. Wire it into `should_retry`.
5. Budget the spiral: `bounded_retry(op, max_attempts=3, max_total_time=1.0)` — give up when *either* limit hits.

## Break step (mandatory)

`break_payload.py` prices the spiral: an always-failing operation with unlimited-looking attempts. First run: 10 attempts, all wasted. Add `bounded_retry`: 3 attempts, then surface. Compute (in the payload's output) what the cap saved — attempts, wall-time, and the observation text the model receives instead of silence.

## Failure injection (perform)

`--mode=dupe`: the same email sent twice because a timeout fired *after* the server accepted the request. Your idempotency key must return the first result instead of re-sending. Then break the key mechanism on purpose (delete the recorded entry) and watch the dupe return — understand what the key actually buys: at-most-once *per key*, not magic.

## Assessment rubric

| Criterion | Pass requires |
| --- | --- |
| Transient retries | flaky op succeeds on attempt 3 with attempts recorded |
| Non-idempotent guard | exactly one attempt, `not retryable` |
| Error classification | 429 retried, ValueError never |
| Idempotency key | duplicate call dedupes; deleting the key re-sends (understood, not accidental) |
| Bounded spiral | attempts capped by count and time |

## Further reading

[Module 07 lesson](../../chapters/module-07/lesson.md) · `harness/retry.py` · [Module 12's retry spiral, priced](../../chapters/module-12/lesson.md).
