# Harness subsystems

```mermaid
flowchart LR
    M[Model<br/>context in, tokens out]
    IN[Instructions<br/>specs, AGENTS.md, hierarchy]
    ST[State<br/>event log, checkpoints, memory]
    VF[Verification<br/>artifact criteria, judges]
    SC[Scope<br/>sandbox, permissions, least privilege]
    LC[Lifecycle<br/>loop, budgets, resume, handoffs]
    IN --> M --> SC --> ST --> VF --> OUT[Verified result]
    LC -.controls.-> M & IN & SC & ST & VF
```
