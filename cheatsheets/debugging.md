# Debugging from traces — cheatsheet

**Workflow:** replay -> first anomalous event -> context-as-seen -> classify -> fix the LAYER -> replay-signature regression test.

**Taxonomy:** schema rejection · transient error · permission denial · loop pathology · budget exhaustion · verification failure.

**Quick reads:** identical calls repeated = loop; tokens climbing without progress = compaction pressure; denials then alternate-channel writes = injection pivot; "verified" but broken = criteria gap.

**Sample by interestingness:** errors, slow turns, budget near-misses — never uniform random.
**Logs are the exfiltration archive:** redact, encrypt, retention, RBAC.
