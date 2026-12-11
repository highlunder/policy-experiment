# Prior art from statistical disclosure control (SDC) for outputs, mapped onto the toy output-policy engine

As of 2026-12-11. Grades: **strong** = primary guidance, peer-reviewed or official docs; **moderate** = reputable secondary, or only an abstract/snippet seen; **weak** = blog/forum; **[inferred]** = my own synthesis. Read-only task; no file was modified.

## Summary
- **The spec is a miniature of the "rule-of-thumb" model in output checking.** The field uses such rules as triage ahead of a human, not as final release authority. [strong: [Bond et al. 2015](https://cros.ec.europa.eu/system/files/2024-02/Output-checking-guidelines.pdf) §1.4; [ACRO paper](https://arxiv.org/abs/2212.02935)]
- **"10" is a convention, not a derivation.** Three is the only threshold with a statistical rationale. Ten spread because a UK statistics office used it and others copied it, and data owners' values range from 3 to 30. [strong: [Ritchie 2022](http://www.tdp.cat/issues21/tdp.a445a21.pdf); [SDAP Handbook v2.0 (July 2024)](https://ukdataservice.ac.uk/app/uploads/thf_datareport_aw_web.pdf) pp.23–24]
- **Every automated checker I found computes n and the contributions itself**, from the data or from the wrapped analysis call. None takes them from the analyst. The manual alternative (the analyst reports the largest contributor) is why dominance is often not actively checked. [strong: see checker table; Bond et al. p.14]
- **The spec's "documented gap" is the same gap ACRO documents.** ACRO states it "does not yet address secondary disclosure (such as checking for differencing across tables)". No classical control is complete; differential privacy is the only principled fix. [strong]
- **A 70 % single contributor trips the 50 % and 40 % rules of thumb, but may not trip ACRO's defaults.** [inferred, arithmetic below]
- **"n ≥ k per row" is the real "no individual ids" control.** A column-name deny-list is a weak backstop. [strong + inferred]

## Thresholds and parameters
| Rule | Typical values | Source | Strength |
|---|---|---|---|
| Minimum contributors | 3 (only statistically grounded); 5; **10 most common**; data owners 3–30; OpenSAFELY: redact ≤7, then round to 5 | [Ritchie 2022](http://www.tdp.cat/issues21/tdp.a445a21.pdf); [SDAP](https://ukdataservice.ac.uk/app/uploads/thf_datareport_aw_web.pdf); [OpenSAFELY SDC](https://docs.opensafely.org/outputs/sdc/) | strong |
| Software defaults for the above | sdcTable `maxN`=3; DataSHIELD `nfilter.tab`=3 (5 "justifiable"); ACRO `safe_threshold`=10 | [sdcTable](https://search.r-project.org/CRAN/refmans/sdcTable/html/primarySuppression.html); [DataSHIELD wiki](https://data2knowledge.atlassian.net/wiki/spaces/DSDEV/pages/714768398/Disclosure+control); [ACRO default.yaml](https://github.com/AI-SDC/ACRO) | strong |
| Group disclosure | No cell holds more than 90 % of its row/column units | Bond et al. p.14 | strong |
| Dominance, largest contributor | ≤50 % of cell total (Eurostat overall rule); "often 40 %" (SDAP) | Bond et al. p.14; SDAP p.65 | strong |
| (n,k) rule | sdcTable default n=2, k=85; ACRO n=2, k=0.90; τ-Argus manual: n=3, k=70 "not uncommon" | sdcTable; ACRO config; [τ-Argus manual](https://julienjamme.github.io/manual_tau_argus_to_quarto/02_Producing_Safe_tables.html) | strong / moderate |
| p% rule | ACRO: remainder after top 2 must be ≥10 % of the largest; sdcTable default p=80. No consensus value. | ACRO `sdcchecks.py`; sdcTable | strong |
| Model output | ≥10 degrees of freedom; DataSHIELD caps parameters at 0.33 × N | Bond et al.; ACRO; DataSHIELD | strong |
| By output type | Frequency tables: 10 units, 90 % rule. Magnitude tables and means: 10 units, ≤50 % largest. **Max, min and percentiles: not released.** Regression coefficients, correlations and test statistics: "safe" class (need ≥10 dof). Residuals and plots of actual data: unsafe. Default class for anything unclassified: unsafe. | Bond et al. §2.1–2.3 | strong |

**Contradictions to keep in view.**
- OpenSAFELY's threshold moved from ≤5 (2023 blog) to ≤7 plus rounding to 5. The reason: with rounding to 5, a redacted-at-5 scheme let a 5 be inferred as 6 or 7. [strong: [OpenSAFELY SDC](https://docs.opensafely.org/outputs/sdc/)]
- Ritchie finds higher thresholds can *raise* risk in some scenarios. He also reports that the old internal analysis behind "above 5–6 differencing drops quickly" is "now lost", so treat that claim as anecdotal. [strong for the paper; single-source for the claim]
- **Arithmetic on the 70 % trap [inferred]:** assume the second-largest person has 10 % of the hours.
  - Top-2 share is 80 %, below ACRO's 90 %.
  - The p-ratio is (100−70−10)/70 ≈ 0.29, above ACRO's 0.10.
  - Neither ACRO default fires. A single-person `max_share` of 0.5 or 0.4 does.

## Rule-based vs principles-based
- **Rules-based:** fixed rules, and release happens only if all are met. It is simple, but it "can provide a false sense of security" and blocks safe outputs. **Principles-based:** ask "is this safe?" using risk assessment and context. Cells of 2–3 can be fine; a table can pass the threshold and still be unsafe through secondary disclosure. It needs trained checkers. [strong: SDAP pp.26–27; [Ritchie & Elliot 2015](https://iassistquarterly.com/index.php/iassist/article/view/777/769), abstract only, moderate]
- **The recommended structure is nested.** Rule-of-thumb first, and "the complement … is not necessarily always unsafe", so it goes to principles-based review. Rules are "not a 100 % guarantee". Automatic checking suits remote execution, where scripts run on the full data and results come back. [strong: Bond et al. pp.11–12]
- **Mapping onto SAFE / HOLD / VIOLATION [inferred]:**
  - VIOLATION fits categorical bans: forbidden content, and classes that are "not released" (max, min, percentiles).
  - HOLD fits a failed statistical rule that is eligible for exception. ACRO's "fail" goes to a researcher exception request and then a human checker, on three conditions: not disclosive, significant, exceptional. [strong: ACRO paper]
  - The spec's `on_small_group` switch is exactly the rules-vs-principles dial.
- **Auto-approve is stronger than field practice.**
  - ACRO aims "to assist human checkers rather than seeking to replace them". Safe outputs are expedited; unsafe ones are prioritised for review. [strong: ACRO paper and repo]
  - OpenSAFELY has two human checkers on every release. [strong: [docs](https://docs.opensafely.org/output-checking/)]
  - DataSHIELD calls manual review "highly recommended". [strong: [PMC11968321](https://pmc.ncbi.nlm.nih.gov/articles/PMC11968321/)]
  - OpenSAFELY frames automation as suiting routine, repeated analyses, with one-off work needing manual checks. [moderate: [2021 blog](https://www.bennett.ox.ac.uk/blog/2021/09/exploring-automated-output-checking-with-opensafely/)]

## Automated checkers
| Tool | What it checks | How it gets n / contributions | Source |
|---|---|---|---|
| ACRO / SACRO | Threshold 10, p-ratio 0.1, NK (2, 0.9), dof 10; statuses pass/fail/review; optional suppression and rounding; custodian-set YAML | Wraps the analysis call (`acro.crosstab` replaces `pandas.crosstab`). It builds count and custom-aggregation tables (top-n sum, top-2 sum, max) from the DataFrame itself. The analyst supplies nothing. Evidence is computed separately from a risk-appetite config. (strong, read via summarising fetch) | [paper](https://arxiv.org/abs/2212.02935); [repo](https://github.com/AI-SDC/ACRO) |
| OpenSAFELY | ≤7 redaction, rounding to 5; two human checkers; reviewers require the underlying data behind figures | Human review of researcher-supplied outputs and counts. Not automated. | [docs](https://docs.opensafely.org/output-checking/) |
| DataSHIELD | Server-side filters: tab 3, subset 3, glm 0.33, `levels.density` 0.33, string 80 chars | Computed server-side per call; custodians set thresholds, analysts do not | [wiki](https://data2knowledge.atlassian.net/wiki/spaces/DSDEV/pages/714768398/Disclosure+control); [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11968321/) |
| τ-Argus | Threshold, (n,k), p%, pq; secondary suppression | Reads microdata and builds tables itself, storing the top-n contributions per cell. Alternatively takes ready-made tables with extra information. | [manual](https://julienjamme.github.io/manual_tau_argus_to_quarto/02_Producing_Safe_tables.html) (moderate) |
| sdcTable | freq, nk, p, pq | Frequency works on aggregates. Dominance rules "can only be applied if micro data have been used as input". | [CRAN docs](https://search.r-project.org/CRAN/refmans/sdcTable/html/primarySuppression.html) |

**Answer to open question 1 from practice:** the tools recompute, and the analyst is not trusted with n. I found no tool that trusts analyst-reported dominance. Bond et al. p.14 explains why the manual route fails: the analyst "must provide additional information on the value of the largest contributor", this "burdens" them, and the information "has to be removed from the output" before release.

## Differencing and mitigations
- **The spec's trap 4 is a complement attack.** The Jan–Jul figure minus the Jan–Jun figure isolates one person. Denning & Schlörer show q(~F) = q(ALL) − q(F), which is why query-set-size control also restricts large sets. [strong: [Denning & Schlörer 1983](https://faculty.nps.edu/dedennin/publications/InferenceControlsStatisticalDB.pdf) p.74]
- **Classic controls, per that paper:**
  - Query-set-size control is "easily subverted" by trackers.
  - Overlap control blocks overlapping queries but is of "no practical interest" because it destroys utility.
  - Audit-based controls keep a history. The audit expert records a full history as a linear-algebra basis.
  - Table-level controls (order, relative table size) and cell suppression are the other options.
  - None of the table controls "guarantees there are no disclosures".
  - A survey reaches the same conclusion: no single method stops both exact and partial disclosure. [moderate (abstract seen): [Adam & Wortmann 1989](https://www.doi.org/10.1145/76894.76895)]
- **Principled alternative:** "overly accurate answers to too many questions" destroy privacy. [strong: [Dinur & Nissim 2003](https://www.cs.cornell.edu/~shmat/courses/cs6431/dn03.pdf); moderate via [differentialprivacy.org](https://differentialprivacy.org/reconstruction-theory/)] Differential privacy (noise plus a cumulative budget) is the answer. [strong: [NIST SP 800-226, 2025](https://csrc.nist.gov/pubs/sp/800/226/final)] It is not workshop-sized.
- **Field practice is mostly human plus rounding:**
  - Checkers must consider previously released output (Bond et al. p.11).
  - SDAP says a table can meet the threshold alone and still disclose when differenced (p.23).
  - OpenSAFELY warns that N can change to N+1 across report iterations. Its mitigation is rounding applied consistently across the whole report. [strong: [OpenSAFELY SDC](https://docs.opensafely.org/outputs/sdc/)]
  - ACRO plans to "at least flag" cross-output differencing within a session, which it does not yet do. [strong: ACRO paper]
- **Refusals leak.** Query denials can leak information; "simulatable" auditors are designed so that denials do not. [strong: [Kenthapadi et al. 2005](https://seclab.cs.georgetown.edu/bibliography/DBLP_conf/pods/KenthapadiMN05.html), abstract level] The spec's `Decision` reasons "naming the row" tell a data-blind analyst that this row has n<k. [inferred]
- **Realistic for a toy [inferred]:**
  - Keep a ledger of released rows, each with the set of internal person ids behind it (never released).
  - Flag HOLD when a new row's set differs from an earlier row's by 0 < |AΔB| < k.
  - This is pairwise and misses three-way combinations.
  - A threshold alone does not help here: 12 people in Jan–Jun and 13 in Jan–Jul both clear k=10, yet the difference is one person.

## Recommendations (proposals for the pair)
- **Q1, who computes n and shares: the engine.**
  - Keep `check()` pure, but build `Result` through an engine-owned aggregation helper that works from the data. This is ACRO's wrapper pattern.
  - Count distinct people, not rows.
  - Sum each person's contribution before taking the largest share. The long-format hours data has several rows per person.
  - Add a "lying analysis" test: the analyst reports n=50 for the two-person unit, and the engine must still say HOLD or VIOLATION.
  - If analysis-supplied fields are kept for speed, mark them untrusted in the `Decision`.
- **Q2, k and share: per dataset, set by the data owner.**
  - Add per-*output-form* rules rather than per-question wording: count, magnitude (sum or mean), extreme (max, min), model. Dominance only makes sense for magnitudes.
  - Max and min should be VIOLATION.
  - The analyst must never be able to loosen a parameter.
  - Default `on_small_group` to HOLD. Reserve VIOLATION for forbidden content.
- **Q3, differencing: out of scope for enforcement in v0.**
  - Keep the "passes with the wrong answer" test and cite ACRO as precedent.
  - Offer the ledger above as a stretch goal.
  - Name differential privacy as the real fix, not a workshop task.
  - Consider rounding released hours consistently.
- **"≥ 10":** adopt it as a dataset-level policy value labelled "convention (ONS / Eurostat guidance), not derived", with the unit written as distinct people.
  - Check that the synthetic "all units ≥ k" test is consistent with k=10.
  - Note that k=10 does not close trap 4.
  - Pick `max_share` 0.5 (Eurostat) or 0.4 (SDAP) so trap 3 fires.
  - Consider a later top-2 (n,k) rule.
- **"No individual ids":** reframe it as an outcome, "no row represents fewer than k people, and no record-level output". That survives column renaming.
  - Name lists are weak. Renamed or hashed columns slip through, and quasi-identifiers such as ZIP + gender + birth date make 87 % of the US population unique. [strong: [Sweeney 2000](https://dataprivacylab.org/projects/identifiers/paper1.pdf), snippet-level; moderate]
  - Fail-safe default: allow-list output columns rather than deny-listing names. The field's own default is "unsafe" for unclassified outputs (Bond et al. p.10), and the general principle is [Saltzer & Schroeder](https://www.cs.virginia.edu/~evans/cs551/saltzer/) (strong). [inferred application]
  - DataSHIELD's content-based `levels.density` (0.33) targets microdata, not aggregates.
  - Show failure reasons to the data owner or approver, not to the data-blind analyst.

## Verdict
The core design (threshold plus dominance plus forbidden columns, three-way verdict) matches established rule-of-thumb practice. Four points are well supported:
- k=10 is convention.
- Tools recompute n and contributions.
- The rule layer is triage for a human.
- Differencing is an acknowledged hole even in ACRO.

Less certain: exact dominance values (sources disagree, 40–50 % single-share, (2, 85–90) top-n), and how far the toy can approximate session-level protection. Trust the picture on structure and parameters; treat the ledger idea and the arithmetic on the 70 % trap as my reasoning, not literature.

## Confidence summary
Confirmed (strong/multi-source): ~17 | Single-source: ~3 | Inferred: ~8 | Unverified: ~2 (approximate, counted over the findings above)

## Open questions
1. SACRO guide and consensus statement (Zenodo [10282526](https://zenodo.org/records/10282526)) could not be read: the PDFs came back as binary. Read them for stated principles on automation limits.
2. Does ACRO's threshold count rows or distinct contributors? This matters for long-format data. [unverified] Inspect `sdc_agg_funcs.py` and `sdcchecks.py` directly.
3. τ-Argus typical (n,k) and p values: two secondary summaries disagree, and the original Hundepool et al. SDC book was not read. [unverified]
4. Ritchie 2022 was read only through the abstract and introduction. The empirical sections on risk per threshold are unread. Read the rest of [the PDF](http://www.tdp.cat/issues21/tdp.a445a21.pdf).
5. SDAP's "often 40 %" dominance value has no cited origin in the pages I read. Check SDAP's reference list.
