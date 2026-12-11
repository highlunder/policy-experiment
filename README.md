# policy-experiment

A toy output-policy engine for pair work: given an analysis result and a data owner's policy,
decide whether the result may be released (`SAFE`, `HOLD` or `VIOLATION`). Synthetic data only.

See [`SPEC.md`](SPEC.md) for the rules, the data, the tests and the open questions.

Status: shared types in `src/policy_engine/`; the rules and the synthetic data are in
progress (see the plan in issue #3).
