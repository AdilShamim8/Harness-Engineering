# Agent loop with guards

```mermaid
flowchart TD
    S[task] --> A[assemble context<br/>under budget]
    A --> MC[model call]
    MC -->|tool calls| P{permission gate}
    P -->|allow| X[execute: retry if idempotent]
    P -->|deny| O[observation: denied]
    X --> O
    O --> E[record event]
    E --> B{budget left?}
    B -->|yes| A
    B -->|no| F[failed: budget]
    MC -->|text| FA[final answer]
    FA --> V{verification:<br/>artifacts pass?}
    V -->|yes| D[verified]
    V -->|no| FV[failed_verification]
```
