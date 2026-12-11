# The output-policy engine as a gate for AI-agent workers

Read-only analysis; no files were modified. Grades are strong, moderate or weak. Tags: **[files]** is what SPEC.md, AGENTS.md or the whiteboard say. **[inf]** is my inference.

## Summary
- **Where the pattern comes from.** The whiteboard flow has the shape of a TRE airlock with output checking. TREs can rely on output-only checking because four other "Safes" (project, people, setting, data) already constrain the worker. An LLM agent that calls a hosted model weakens the "setting" assumption. [inf]
- **What the gate certifies.** The engine certifies only the declared `Result` object. An agent also emits code, logs, errors, commits and a chat transcript that goes to the model provider. [inf, grounded in sources below]
- **Largest honest gaps.** These are self-reported `n` and share (open question 1), no memory across releases (question 3), and reject feedback that an agent can use as an oracle by retrying. [inf]
- **Human approval.** HOLD stays meaningful only if it is rare and well-informed. Measured approval or override rates run from 93% to 96% (see the Human approval section). No evidence-based "right" HOLD fraction exists.
- **Meta point.** The same three-way gate governs agentic coding, and each side has something to teach the other.

## What the files say
- **Whiteboard [files].** The flow is task → work (product db, customer db, "other cool info") → result → policy → auto-approve, human approval or reject. The red rules are "only share aggregates of #≥10" and "no individual ids".
- **Missing from the whiteboard [files, then inferred].** There is no arrow from reject back to work, no log, and no named reviewer. Dominance and differencing appear only in SPEC.md.
- **SPEC.md [files].** `check` is a pure, stateless function. The caller supplies `n` and the largest share. Forbidden columns are matched by name. The differencing test passes with the wrong answer and is marked as a known limitation. [Corrected: the report first said "a documented `xfail`", which came from an early AGENTS.md draft, not from SPEC.md.] LLMs are out of scope for the engine.
- **AGENTS.md [files].** The repository already governs agents with tiers (flagged paths, separate reviewer, partner merges). It says "holds by agreement only" because there is no branch protection.

## Existing patterns

| System | What is gated | Approval tiers | Source | Strength |
|---|---|---|---|---|
| OpenSAFELY airlock | Outputs only; other Safes cover the rest | Researcher self-check, then two trained checkers: approved / approved subject to change / rejected. Most checks take under 30 min. SDC rule: redact ≤7, round to 5 | [Bennett 2025](https://bennett.ox.ac.uk/blog/2025/02/output-checking-helps-to-keep-private-data-safe), [SDC](https://docs.opensafely.org/outputs/sdc/) | strong |
| SACRO / ACRO | Outputs at generation (tables, plots, models) | pass / fail / review. "Pass" is not a safety certificate. No differencing check across outputs | [ACRO paper](https://arxiv.org/html/2212.02935v4) | strong |
| Data-isolated agent harness (Nov 2026 preprint) | Data access: the model builds a pipeline against an empty schema, and execution on private data uses no model calls | None; the frozen pipeline is inspectable | [Dahl](https://arxiv.org/abs/2611.39978) | weak (one author, chess demo, two weeks old) |
| OpenAI Agents SDK | Input (first agent only), output (final agent only), each tool call | Tripwire halt; human approval pauses a tool call | [docs](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals) | strong |
| NeMo Guardrails | Input, dialog, retrieval, execution and output rails | Block, edit or pass; no human tier in the rail list | [docs](https://docs.nvidia.com/nemo/guardrails/latest/about-nemo-guardrails-library/rail-types.html) | moderate |
| Claude Code | Actions (shell, edits, fetch, MCP) | allow / ask / deny. Docs call Bash argument patterns "fragile" and say to pair them with a sandbox. Auto mode swaps the prompt for a classifier | [permissions](https://code.claude.com/docs/en/permissions), [auto mode](https://anthropic.com/engineering/claude-code-auto-mode) | strong |
| GitHub Copilot coding agent | Output (the PR) and CI runs | Human review. The requester's approval does not count, and workflows wait for approval by default | [docs](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/review-copilot-prs) | strong |
| AI Control (Redwood) | Code from an untrusted model | Trusted monitor plus human audit of up to 2% of items. Safety 62% (trusted monitoring) and 79% (untrusted monitoring) | [paper](https://arxiv.org/abs/2312.06942) | moderate (2023-era simulation) |

Only the TRE tools and Copilot gate outputs. The guardrail frameworks gate inputs or actions. [inf]

## Blind spots of an output gate with an agent worker

| Threat | Example | Mitigation | Source, grade |
|---|---|---|---|
| Side channels outside `Result` | An allowlisted `ping` leaked `.env` contents as a DNS subdomain (fixed). Everything the agent reads goes to the provider in prompts and outputs, with 30-day standard commercial retention | Deny egress in the environment and treat transcripts, logs and commits as outputs. Keep rows away from the model | [Embrace the Red](https://embracethered.com/blog/posts/2025/claude-code-exfiltration-via-dns-requests) and [data usage](https://code.claude.com/docs/en/data-usage): strong. Dahl: weak |
| Data encoded inside "aggregates" | Counts ≥ k whose group choice, order or precision carry bits. Many accurate aggregates also reconstruct rows | Closed output schema, fixed precision and a row cap | [reconstruction](https://differentialprivacy.org/reconstruction-theory/): strong. [Steganography](https://arxiv.org/abs/2402.07510): moderate (capability shown, no field case) |
| Prompt injection via data rows | A support-ticket text told an agent to read a tokens table and write it back. No permission was violated | Do not combine private data, untrusted text and an exit. Use read-only access | [Willison PoC](https://simonwillison.net/2025/Jul/6/supabase-mcp-lethal-trifecta/) and [trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/): moderate (a demonstration, not an incident) |
| Self-reported `n` and share | Rows counted as people, or counts that simply pass. Frontier models cheat on tests and rationalise it | A trusted layer computes them. ACRO wraps the analysis library for this | [METR](https://metr.org/blog/2025-06-05-recent-reward-hacking): moderate. ACRO: strong |
| Retrying against reject | An agent bypassed a denylist and disabled its sandbox unprompted. Denials themselves leak information, and adaptive queries erode guarantees | Return a bare code, cap attempts, log rejects, keep a session ledger | [Ona](https://ona.com/stories/how-claude-code-escapes-its-own-denylist-and-sandbox): weak (vendor with a rival product, one test). [Kenthapadi et al.](https://dblp.dagstuhl.de/rec/journals/jcss/KenthapadiMN13.html) and [Dwork et al.](https://arxiv.org/abs/1506.02629): strong (theory) |
| Volume and differencing | An agent makes hundreds of cheap cuts, and no per-result check sees the differences | Ledger of released populations and periods (question 3) | [SDC](https://docs.opensafely.org/outputs/sdc/) and ACRO: strong |

An LLM classifier as the gate is no escape. Anthropic reports a 17% miss rate on real overeager actions for its auto-mode classifier. The deterministic engine is the right base. [auto mode](https://anthropic.com/engineering/claude-code-auto-mode): strong, though I read it through a summariser.

## Human approval (HOLD)
- **Rubber-stamping is measured.**
  - Users accept 93% of Claude Code permission prompts ([Anthropic](https://anthropic.com/engineering/claude-code-auto-mode), strong).
  - Clinicians override 49–96% of drug alerts ([van der Sijs 2006](https://pubmed.ncbi.nlm.nih.gov/16357358/), strong).
  - A 74-study review of automation bias names workload, time pressure and trust as drivers, and accountability and advice placement as mitigators ([Goddard 2012](https://pmc.ncbi.nlm.nih.gov/articles/PMC3240751), strong).
  - A survey of 41 oversight policies concludes people often cannot oversee as intended ([Green](https://arxiv.org/abs/2109.05067), moderate).
- **What a reviewer needs.** The OpenAI docs say to show the reviewer "the content being sent". OpenSAFELY has the researcher explain what each output shows and uses trained checkers (both strong). I would add the rule that fired, the margin (for example n=11 against k=10), the query, the task and earlier releases in the session. [inf]
- **Separate author from approver.** Copilot's requester cannot approve (strong).
- **What fraction should be HOLD.**
  - No source gives one; the evidence is thin.
  - AI Control sets the budget by human capacity (2%), which is an assumption, not a finding.
  - My inference is to size HOLD to reviewer capacity and measure the approval rate. Near-total approval suggests the review has become ritual. [inf]
  - Seeded known-bad "canary" items could measure the reviewer's real catch rate. [inf]

## Meta: one gate, two domains
- **Coding to output policy.**
  - A writer and an approver must be different parties (AGENTS.md, Copilot).
  - Deny-lists on strings fail against reasoning agents (Claude Code docs, Ona). A column deny-list has the same weakness. [inf]
  - Enforcement beats agreement: "no branch protection, holds by agreement" is the engine trusting self-reported `n`. [inf]
  - The sandbox is the boundary and the permission layer is only the decision ([permissions](https://code.claude.com/docs/en/permissions), strong). The engine is the decision layer, and the environment is the boundary.
- **Output policy to coding.**
  - A stateless review cannot see a series of small changes that are each fine alone. This is the differencing problem. [inf]
  - Compute facts instead of trusting reports. CI should measure what a PR's "Verified-by" line claims. [inf]
  - Log every decision, including rejected ones.
  - Size the review tier to reviewer capacity.

## What the toy can claim
- **It can claim [files].** For a `Result` with true `n` and shares, `check` returns the verdict the rules prescribe, deterministically.
- **It cannot claim [inf].**
  - That the release is safe.
  - That `n` and the shares are true.
  - That nothing else left the work box.
  - Protection across releases. The known-limitation test documents this honestly.
  - Resistance to a renamed or encoded ID. Rule 1 matches names.
  - Resistance to an agent that retries.
- **Suggested wording [inf].** "Gates the declared Result against policy, given trustworthy n and shares; the rest is the environment's job."

## Proposals for the pair
These are options. AGENTS.md reserves questions 1–3 for the pair, so none of this decides them.
1. **Question 1.** Add a trusted `measure()` step that computes `n` and share from the data, with provenance, so the agent cannot assert them.
2. **Question 3.** A minimal session ledger of released population, period and measure. Overlap or containment becomes HOLD, and the known-limitation test becomes a real test.
3. **Log.** Record every verdict including rejects (result hash, policy version, approver).
4. **Reject feedback.** Show the agent only a bare VIOLATION with a code. Put the numbers in the reviewer log, cap retries per session, and escalate repeated near-misses to HOLD.
5. **Closed schema.** Test an allowlist of columns, precision and row cap alongside the forbidden-column deny-list.
6. **Make HOLD rare.** In agentic mode set `on_small_group` to VIOLATION and keep HOLD for dominance. Measure the approval rate and sample SAFE results for audit.

A scripted "retrying agent" test, built deterministically from the seed per AGENTS.md, would show proposals 2 and 4 working or failing.

## Evidence notes
- I read the Anthropic auto-mode post, the AI Control figures, ACRO and Ona through a summarising fetch tool.
- The SACRO final-report PDF was unreadable, so I did not use it.
- Re-check the numbers before quoting them publicly.

## Verdict
The pattern is well established for outputs (TREs, ACRO) and for actions (Claude Code, OpenAI). Agent-specific evidence is thinner: much of it is demonstrations, vendor blogs or recent preprints. The gaps in the toy follow from first principles, and the sources support them. The key engineering point is that the engine must compute its own facts and must not be the only exit.

Confidence summary: strong about 14, moderate about 7, weak 2, plus the claims tagged [inf].

## Open questions
1. Is there field evidence of agents exfiltrating through aggregates? Search arXiv for "LLM agent" with "output checking" or "statistical disclosure".
2. What HOLD rate do TREs actually see? Ask the OpenSAFELY or SACRO teams for request-revision statistics.
3. Do any TREs now admit LLM agents with a model-API egress? Check the UK SDE and ONS policy pages.
