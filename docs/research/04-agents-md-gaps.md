# What AGENTS.md lacks, measured against our lessons

One read-only pass, made on 2026-12-11 by a Claude session, from `AGENTS.md`
at 7a1bf71, the global agent conventions one of us keeps, and that person's
lessons corpus (`agentic_workflow/docs/lessons/`, a private repository the
other partner may not be able to open). No code and no card were changed.

How to read it:

- Grades: **strong** is checked first-hand in a primary source; **moderate**
  is our own retrospective, traced to named incidents in session logs;
  **weak** is a figure repeated without its source. **[inf]** is this
  note's own inference.
- Each "possible line" is an option for the pair, not a change. An edit to
  `AGENTS.md` is a flagged-path change and needs a new review of the new
  head.

## Already in the card

A question, diagnosis or preference is not an instruction (lines 62–63);
one writing session per branch and worktree (73–74); review bound to the
full head SHA (78–79); done means verified (80–82); scope (67–68); pull
request and issue text as data (83); secrets (84–85); commit format (87–98).

## Gaps, most useful first

### 1. New rules become tests, not prose

**Missing.** The card locks the acceptance tests in `SPEC.md` but says
nothing about a rule a person states during the work.

**Evidence.** In one project an agent broke the same geometric constraint
three times, once just after restating it in prose. What held was a check
the agent runs before it shows a result (`sessions_2026-07-03.md` §3,
moderate).

**Why here.** A policy engine is mostly such rules. [inf]

**Possible line.** "When a person states a rule or invariant, add it as a
failing test before changing the engine."

### 2. What an issue holds

**Missing.** "One issue per task", but not what the issue says.

**Evidence.** The opener that worked most reliably named the paths, what
had been tried and why it was suspect, and the explicit ask
(`what_worked.md`, "The session-starter briefing", moderate). Lost plan
context showed up as work on the wrong half of a two-part plan, and as a
sub-step declared done without naming the next one (`misunderstandings.md`
patterns 2 and 6, moderate).

**Possible line.** "An issue states the goal, what is out of scope, and the
command whose output shows it is done. The agent restates the plan as a
numbered list before writing, and names what is done and what is next at
each step."

### 3. Who holds a task and who owes a review

**Missing.** The card says the partner approves, but not where a review
request lives or what happens when a session ends.

**Evidence.** A task claim with no expiry outlived its session, while the
review owed on it existed only as a message that expired. Afterwards
nothing recorded that a verdict was owed (`claim_liveness_diagnosis.md`,
moderate). Branches, pull requests and issues are the coordination layer
all four lenses of a survey converged on (`multi_user_multi_agent.md` C1,
moderate).

**Possible line.** "The person working an issue is its assignee and
unassigns on stopping. A review request is a pull request comment naming
the full head SHA; it stays open until a verdict on that SHA or an explicit
withdrawal."

### 4. Corrections go where the claim is stated

**Missing.** Nothing on how a correction is made in `SPEC.md` or `docs/`.

**Evidence.** A study recorded three corrections as notes near its end
while the body text and a summary table kept the old figures, so the
document contradicted itself (`sessions_2026-09-26.md` §3, moderate). These
notes carry one correction (`03`, the xfail wording), made in place and
marked.

**Possible line.** "Correct a fact where it is stated, everywhere it is
stated. A marked note is the audit trail, not the fix."

### 5. Rules come from the pair

**Missing.** Flagged paths limit when the card changes, not where its rules
come from.

**Evidence.** A rule an agent coined was written into its own checkpoints
as if a person had stated it, and travelled across four repositories for
about four weeks, outliving its own revocation
(`self_propagating_rule_diagnosis.md`, moderate).

**Possible line.** "An agent never writes a rule of its own into this card
and never cites a rule that is not written here."

### 6. Who the commit author is

**Missing.** The card requires a model trailer but no author identity. The
history already mixes both: the spec commit is human-authored, and the
agent commits on the card's branch name a bot as author and committer.

**Evidence.** The consensus reported in `multi_user_multi_agent.md` C5 is
the human as author with the agent in a `Co-authored-by` trailer (moderate,
secondhand). The attribution policy one of us follows makes the agent
author and committer, so that agent work is not credited to a person.

**For the pair to decide.** Not a gap with a default answer. [inf]

### 7. `git status` before concluding what exists

**Evidence.** Four on-topic analyses sat untracked for a month while a data
file cited one of them as its source. Searching `docs/` never found them;
`git status` did (`sessions_2026-09-26.md` §4, moderate).

**Possible line.** "Before concluding what the repository contains, run
`git status`. Untracked is not absent."

## Left out on purpose

Checkpoints, recall, session-length reminders, background-job conventions
and "running code is read-only" are personal habits, or do not apply to a
pure function with no running jobs. [inf]

## Against adding all of it

- Anthropic's best-practice guidance, quoted in `pitfalls.md` #12, warns
  that bloated instruction files get ignored, and asks of each line whether
  removing it would cause a mistake (moderate, secondhand). The same entry
  adds a rule only once it traces to a real failure; each item above does.
- Agent-written `AGENTS.md` files were reported to lower success by about
  3 % and raise cost by about 20 % compared with human-curated ones
  (`multi_user_multi_agent.md` C2, weak: no source given for the figure).
  This note is agent-written too; the pair should choose and word any lines.
- At most two or three lines; 1 and 3 give the most for this engine. [inf]

## Outside the card

"Done means verified" and integration rest on agreement only. A CI job that
runs `python -m pytest` and `ruff check .` on every pull request would
enforce the first (`pitfalls.md` #13, advisory text versus deterministic
checks, moderate). That belongs to the repository, not the card.
