# Whiteboard flow vs SPEC.md: comparison

Read: SPEC.md, README.md (spec only, no code), AGENTS.md, and the photo. Tags: **[read]** is in the files or photo, **[inferred]** is my reasoning. No files were modified.

## Summary
- **The verdicts map cleanly.** auto-approve = SAFE, human approval = HOLD, reject = VIOLATION. Both red rules map to spec rules 2 and 1. **[read]**
- **Each side has things the other lacks.** The spec's dominance rule and four traps are not on the board. The board's three data sources, the loop and "other cool info" are not in the spec. All three exits on the board lead nowhere. The spec stops at a verdict, so what HOLD resolves into, who sees a rejection, and who owns the policy are undefined on both.
- **Most threats reduce to one dependency.** Rules 2 and 3 are only as good as the self-reported `n` and share (open question 1). **[inferred]** Every acceptance test supplies an honest `n`.
- **Test coverage is thin.** Only differencing (as a known limitation) and an exact-name `person_id` column are covered. Renamed ids, pivots, overlapping queries, reject-probing, malformed results and caller-supplied policies are untested.
- **Open questions 1 and 3 are coupled.** Cheap differencing detection needs to know who contributed to each release. That is "the engine computes `n`" in a privacy-safe form. **[inferred]**

## Photo, checked against the brief's reading
Confirmed:
- task → work.
- Three database shapes attach to work.
- A curved arrow labelled "result" runs from work to policy.
- Policy has three exits: auto-approve, human approval and reject.
- The red rules are as transcribed.

Differences and additions:
- The database lines have **no arrowheads**, so read/write direction is unknown.
- The "human approval" arc is an **open C-shape without an arrowhead**. It could be a reviewer node that the arrow enters, or a feedback loop. I cannot tell which.
- No exit has a destination box. There is no analyst, data owner or consumer on the board.
- "#" in "aggregates of # ≥ 10" is undefined. It could mean rows, customers or people.
- "no individual ids" is in quotation marks, as a property rather than a column name.
- The work box is partly outlined in red. Faint erased marks are unreadable.

## Mapping table
| Board | Spec counterpart | Gap |
|---|---|---|
| task → work | "analyst runs code on data they may not see" | No Task/Work type. Analyst or agent is not drawn. |
| product db, customer db, other cool info | One synthetic hours table (person, unit, project, month) | Three sources against one. Nothing for customer or "other". |
| "result" arrow | `Result` (rows, `n`, share) | Board shows no source for `n` and share. |
| policy box | `Policy` plus `check()` | Board has no author. |
| auto-approve | SAFE | none |
| human approval (arc) | HOLD | Spec never says what a person does. |
| reject | VIOLATION | No feedback arrow either way. |
| red: aggregates of # ≥ 10 | Rule 2 (k, `on_small_group`) | Board is a hard rule. The spec has no "aggregate-only" rule. |
| red: "no individual ids" | Rule 1 `forbidden_columns` | Board is semantic, spec is lexical. |
| none | Rule 3 dominance, the four traps, Q3 | Spec only. |
| other cool info | none, no test | Board only. |

## Mismatches
1. **Unit of protection.** The spec's `n` counts distinct people in an hours table. The board's customer and product databases suggest customers or firms may be the protected entity. After a join, `n` and the share may be counted on different entities. **[inferred]**
2. **What HOLD leads to.** If the arc is a loop back to work, then reject and retry plus a stateless engine is a trial-and-error loop. This is the exact shape that defeats differencing. Spec gaps: what the reviewer sees, partial release, and whether an approval is bound to the exact result (a digest).
3. **Reject feedback.** The spec's Decision carries "one reason per rule, naming the row". If it reaches the analyst, it is an oracle. The board does not say who receives it.
4. **Policy provenance.** `check(result, policy)` takes both as arguments, and the runner takes two JSON files. Nothing stops the party supplying the result from supplying the policy. There is no validation (k = 0, share ≥ 1). **[inferred]**
5. **Statelessness.** The spec and AGENTS.md demand a pure function. The board has no memory. State can stay pure if a release log is passed in and returned. **[inferred]**
6. **Sole egress.** The board draws policy as the only exit from work. The spec never states it. Without it, `check` is advisory. **[inferred]**
7. **Severity.** The board implies reject for small groups, while the spec makes it configurable. This is a choice for the pair.

## Threat table
| Threat | Caught by rule? | Test? | Gap / proposal |
|---|---|---|---|
| Differencing across releases | No (stateless) | Yes, as known limitation (test 6) | Release log plus contributor sets (see Q3). Subtracting padded queries is classic ([The Tracker: A Threat to Statistical Database Security, 1979](https://faculty.nps.edu/dedennin/publications/TrackerThreat.pdf); strong). |
| Overlapping queries, each n ≥ k | No | No | Same fix. Each release is SAFE alone. |
| Subtraction within one result (held row withheld, total kept) | No | No | Complementary suppression ([SDC Handbook](https://research.cbs.nl/casc/Handbook.htm); moderate: landing page and search snippets, definition text not opened). Spec does not model partial release. |
| Linkage across joined sources | Only if `n` counts the right entity | No | `n` per entity type, take the minimum. Quasi-identifier combinations are what k-anonymity addresses ([k-anonymity, 2002](https://dataprivacylab.org/projects/kanonymity/); strong). |
| Self-reported `n` or share | No | No | Engine recomputes from per-row contributions, or document as a marked limitation. |
| Reject-feedback probing | No | No | Analyst sees verdict class only. Reasons, `n` and share go to an owner log. Denials can leak ([Simulatable Auditing, PODS 2005](https://seclab.cs.georgetown.edu/bibliography/DBLP_conf/pods/KenthapadiMN05.html); strong). Add a retry budget. |
| Renamed or derived id columns, ids as row keys, pivots with a column per person | No (exact-name match) | Only exact `person_id` | Allowlist `allowed_columns`, normalise names, add a cardinality check. |
| Near-identifying columns (join month, exact rate) | Only via honest `n` | No | Same as linkage. |
| Dominance by top-2 contributors, or signed values (profit) | Top-1 only | No | (n,k) rule ([SDC Handbook](https://research.cbs.nl/casc/Handbook.htm); moderate). Define share for negatives. |
| min / max / median | Only if share is honest (max → 1.0) | No | Add a `statistic` field. |
| HOLD fatigue | HOLD is the control | No | Show reasons and digest. Log the HOLD rate. Human oversight can decay to rubber-stamping ([Flaws of Policies Requiring Human Oversight, 2022](https://arxiv.org/abs/2109.05067); moderate in its own domain, weak for this queue). |
| Caller-supplied weak policy | No | No | Owner-loaded policy plus validation. |

## Missing test cases
| Input | Expected |
|---|---|
| Row `n` = 100, share = 0.01, but contributors list shows one person | Under trust: SAFE, marked known limitation like test 6. Under engine-computes: HOLD or VIOLATION. |
| Columns `unit, pid, hours` | VIOLATION under an allowlist. Under the denylist: SAFE, marked limitation. |
| Columns `unit, p001, p002, …` (pivot) | VIOLATION |
| Row missing `n` or share | VIOLATION (fail closed) |
| `n` = k and `n` = k−1; share = `max_share` and `max_share`+ε | SAFE, `on_small_group`; SAFE, HOLD |
| Empty result, no forbidden columns | Pair to decide. I would propose SAFE. |
| Policy with `min_group_size` 0, `max_share` > 1, or `on_small_group` "SAFE" | Rejected as invalid, never SAFE |
| Two-person unit, forbidden column and 70 % row in one result | VIOLATION, three reasons, each naming its row (AGENTS.md asks for combinations) |
| Row-level output, `n` = 1 per row, k = 10 | `on_small_group` on every row |
| Jan–Jun (n = 10), then Jan–Jul (n = 11), same unit | Before Q3: both SAFE, marked. After Q3: second is HOLD. |
| Profit per project with a loss-making contributor | Pair defines share for signed values, then test it |
| HOLD through the runner | Exit code distinct from SAFE |

## Implications for the open questions
- **Q1.** On the board, policy sees only the result. There is no arrow from the databases to policy, so work must report `n` and share. The red rule "aggregates of # ≥ 10" is only meaningful if `#` can be trusted. Two options: **(a)** trust, with a trusted aggregation primitive inside work that emits value, `n` and share together; **(b)** `Result` carries per-row pseudonymous contributions that the engine uses to recompute `n` and share and then strips. Option (b) keeps `check` pure and needs no database access.
- **Q2.** The board shows one fixed 10 and no per-question notion, which suggests fixed per dataset. With three sources a per-source k is plausible. The board gives no dominance value.
- **Q3.** The board has no memory. An automated agent running many tasks makes repeated queries normal, not an edge case. Options: a release log, a contributor-overlap check (needs Q1 option b), a query budget or coarse granularity, or accept and document.

## Proposed spec changes (for the pair to decide, not decided here)
1. State that the engine is the sole egress, and that the data owner loads the policy rather than the party supplying the result.
2. Define "aggregate" and the unit behind `n` per source.
3. Define what HOLD resolves to: approve (bound to a digest of the result), reject, or return. Define what the reviewer sees.
4. Split Decision into an owner view (full reasons) and an analyst view (verdict class only).
5. Fail closed on missing or invalid inputs. Validate the policy.
6. Add `allowed_columns` with name normalisation alongside `forbidden_columns`.
7. Add the tests above. Mark the lying-`n` case as a known limitation until Q1 is decided.
8. Decide Q1 and Q3 together. Pass a release log in and out to keep `check` pure.
9. Optional: extend rule 3 to an (n,k) form.

## Verdict
The mapping between board and spec is sound. The weaknesses are in what neither source defines: the destination of each exit, the policy's owner, and the trust placed in `n` and share. The threat analysis and test gaps are my reasoning from the two documents. The external sources support the general concepts but not this design specifically. Trust the mapping and the gap list. Treat the proposals as options.

## Confidence summary
Confirmed: 4 (verdict mapping; both red rules mapped; spec says pure function; spec has six tests) | Single-source: 0 | Inferred: 14 (all threat verdicts, mismatches 1–6, Q1–Q3 implications) | Unverified: 0. External source grades: strong 3, moderate 2, weak 1.

## Open questions
1. Is the human-approval arc a reviewer node or a loop? Ask the pair.
2. Does "#" mean rows, customers or people? Ask the pair.
3. Are the database lines read-only? Ask the pair.
4. What do the (n,k) and complementary-suppression passages say verbatim? Open the SDC Handbook PDF chapter on magnitude tables.
