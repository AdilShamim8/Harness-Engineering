# Agent loop & budgets — cheatsheet

```
loop: assemble context -> model call -> tool calls?
         yes: permission gate -> execute (retry if idempotent) -> observe
         no:  final answer -> verify against criteria -> terminal state
       budget check between turns
```

**Terminal states:** completed · verified/failed_verification · failed · interrupted. Never "stopped".

**Budgets:** turns (loops) · tokens (context) · tools (ping-pong) · time (slow-forever). Exhaustion routes: decompose / resize / escalate.

**Fix a ping-pong loop:** dedupe by (name, args); actionable error text; caps with escalation.
**Cancel safely:** cooperative > kill > never context-exhaustion. Checkpoint before risky ops.
