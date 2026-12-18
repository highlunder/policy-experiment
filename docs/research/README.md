# Research notes on the flow and the spec

Four read-only research passes, made on 2026-12-11. Files 01–03 come from
Claude research subagents, each from [`SPEC.md`](../../SPEC.md), a
whiteboard photo of the intended flow (not in this repository) and web
sources. File 04 comes from a Claude session, from `AGENTS.md` and one
partner's lessons corpus.

| File | Question |
|---|---|
| [`01-flow-vs-spec.md`](01-flow-vs-spec.md) | How does the whiteboard flow map onto the spec, and what gets past it? |
| [`02-sdc-prior-art.md`](02-sdc-prior-art.md) | What does statistical disclosure control already know about thresholds, dominance, checkers and differencing? |
| [`03-agent-worker-gate.md`](03-agent-worker-gate.md) | What changes when an AI agent does the "work"? |
| [`04-agents-md-gaps.md`](04-agents-md-gaps.md) | What does `AGENTS.md` lack, measured against our lessons? |

The whiteboard flow: task → work (product db, customer db, other info) →
result → policy → auto-approve / human approval / reject. Red notes: "only
share aggregates of # ≥ 10" and "no individual ids".

How to read them:

- Each claim carries a source and a grade (strong, moderate, weak) or is
  marked as the report's own inference. Nobody has re-checked the sources;
  re-check a number before quoting it.
- Everything under "proposals" is an option for the pair. The open questions
  in `SPEC.md` are still open.
- Corrections made after the reports came back are marked `[Corrected: …]`.

Where 01–03 agree:

1. **The engine should compute `n` and the shares itself** (open question 1).
   Every automated checker found does; none trusts the analysis.
2. **Differencing is a known hole even in production tools**, so keeping it
   out of scope for now is defensible (open question 3). A small ledger of
   released rows is the stretch goal; differential privacy is the real fix.
3. **"≥ 10" is a convention, not a derivation.** It is the most common
   threshold, but it does not close the mid-year-joiner trap.
4. **A column deny-list is weak.** "No individual ids" works better as an
   outcome (no row stands for fewer than k people) plus an allow-list of
   output columns.
5. **Reasons naming the row are an oracle** if the analyst sees them. Show the
   analyst the verdict only and the data owner the reasons.
