# Injection defense stack

```mermaid
flowchart TD
    U[untrusted content] --> H[1. instruction hierarchy<br/>bracketed as data]
    H --> M[model] -->|tool call| P[2. least privilege<br/>deny by default]
    P -->|allowed risky| G[3. approval gate<br/>fail-closed]
    P --> E[4. sandbox + egress allowlist]
    G --> E --> X[execute]
    X --> O[5. verification from artifacts]
    O --> A[6. audit everything<br/>7. secrets hygiene]
```
