# Long-running agent choreography

```mermaid
flowchart TD
    subgraph S0[Session 0: initializer]
        I[init.sh] --> INV[guarded JSON inventory<br/>all passes=false]
        INV --> PR[progress record]
        PR --> C0[first commit]
    end
    C0 --> SN[session n]
    subgraph SN[session n: routine]
        R1[read ground truth:<br/>git log + progress] --> R2[pick ONE item]
        R2 --> R3[smoke test:<br/>catch inherited breakage]
        R3 --> R4[implement + verify]
        R4 --> R5[guarded update false-to-true<br/>clean-state commit]
    end
    SN -.resumes from.-> HO[handoff:<br/>inventory + progress + next step]
    SN --> DONE[inventory 100%<br/>+ clean-checkout suite green]
```
