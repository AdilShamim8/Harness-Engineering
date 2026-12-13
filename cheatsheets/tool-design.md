# Tool design — cheatsheet

**Contract:** name+description · typed input schema · handler · idempotent flag · risky flag.

**Failure classes:** permanent (schema/unknown tool -> error result, no retry) vs transient (handler exception -> raise to retry gauntlet).

**Messages must be actionable:** "parameter 'limit' must be int, got str (value: 'many')" — one-step model correction.

**Ranking:** narrow typed tools > mode+JSON > generic `run(command)`.

**Normalization:** JSON-safe, truncated to region budget, taxonomized errors.

**MCP:** servers expose tools; client translates — server output (incl. descriptions) is UNTRUSTED.
