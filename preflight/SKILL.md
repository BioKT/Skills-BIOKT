---
name: preflight
description: Help a researcher (usually a student) write a short pre-flight note before a calculation or campaign of runs (BIOKT Handbook Ch. 4, rule 4) — the question, their prediction and a pre-mortem in their own words, with the setup facts read from the input files — then compare the prediction with the result when the campaign closes. Advisory, never a gate. Works for any engine or method (MD with GROMACS, Amber or OpenMM, enhanced sampling, QM, analysis). Use when planning a new calculation or campaign, when a pilot has just run, when asked for a pre-flight note, with `check` once inputs exist, or with `close` when results are in.
argument-hint: "[title] | check [title] | amend [title] | close [title] | help"
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
---

# /preflight — A short note before you run, and a look back after

BIOKT Handbook, Chapter 4, rule 4: before a campaign runs, write down what you are
asking, what you expect and how it could go wrong. The point is not paperwork. A
prediction written **before** the results exist is the only way to learn whether your
intuition about a system is any good, and a two-minute pre-mortem catches most of the
mistakes that waste a month of compute.

**This skill is a colleague, not an examiner.** Nothing here blocks a launch, grades an
answer, or declares anyone "not ready". It helps, advises once, and lets the researcher
decide.

**One note per question, not per job.** A note covers every run that answers the same
question with the same protocol (3 systems × 4 temperatures × 3 replicas, a set of
umbrella windows, a conformer screen). It stays **open** until the campaign closes.
Growing the set is an amendment; a new question is a new note.

## Actions

| Invocation | Action |
|---|---|
| `/preflight [title]` | Write a note: the thinking in the researcher's words, the setup facts from the inputs |
| `/preflight check [title]` | Compare an open note with the input files, run by run; report only |
| `/preflight amend [title]` | Record that an open campaign grows or changes, and why |
| `/preflight close [title]` | Close a note: put the prediction next to the result |
| `/preflight help` | Print this table and the fields of the note, then stop |

---

## Two kinds of field

| Kind | Fields | Who writes them |
|---|---|---|
| **Thinking** | Question, Prediction, Pre-mortem | The researcher, in their own words. The agent never writes, suggests, completes or rephrases them. |
| **Setup** | System, Method, Runs, Cost | Read from the input files and pilot output by the agent; the researcher confirms or corrects. |

The thinking fields are where a note earns its keep, and an agent-written prediction
looks plausible and tests nothing. The setup fields are facts: asking someone to recite
their `.mdp` from memory is an exam, not thinking.

## How to behave (all modes that talk to the researcher)

1. **Ask in one go, not field by field.** One message asking for the thinking fields
   together; follow-ups only for what is genuinely missing, **at most three in total**.
2. **Reuse what was already said.** If the researcher already stated the question, an
   expectation or a worry earlier in this session, quote it **verbatim** and ask whether
   it stands. Their words from the chat are still their words.
3. **Record verbatim.** Fix obvious typos at most. Do not expand, add units, or improve.
4. **Challenge, don't supply.** You may point out a contradiction ("your earlier note on
   this system expected the opposite trend"), ask *why*, or ask *which quantity*. You may
   not propose the answer, a value, or a list of options for a thinking field.
5. **"I don't know" gets teaching, not a mark.** Explain *how they could find out* (a
   pilot gives the cost; a published value or an earlier run gives a basis for a
   prediction; asking "what would surprise me?" gives a failure signal), never the
   answer itself. Record it under **To find out**, with the how, in their words or as a
   plain pointer ("pilot → ns/day").
6. **Show what good looks like, from elsewhere.** In guided mode (below), you may show
   one note from [references/examples.md](references/examples.md) as a model, chosen
   from a *different* system or method from the one at hand. If that file has no
   examples yet, skip this.
7. **No verdicts.** Never say "not ready", never score the answers, never comment on
   their scientific quality. That conversation belongs to the one-to-one.
8. **Stay method-neutral.** Ask about "the calculation" and "the runs" until the
   researcher names an engine or a method.

### Guided or short

Count the closed notes in `LABNOTEBOOK.md` (`**Status**: closed`).

- **Guided** (fewer than 2 closed notes, or the researcher asks for it): briefly say why
  each thinking field matters as you ask, offer an example note (rule 6), and teach on
  "I don't know" (rule 5).
- **Short** (2 or more, or the researcher asks): just ask. No explanations unless asked.

Either way the note has the same fields.

---

## Action: `/preflight [title]`

### Step 1 — Gather the thinking

1. Check the working directory is the project root (has `README.md`); if not, ask.
2. Look back over this session for anything the researcher has already said about
   the question, what they expect, or what worries them. Quote what you find.
3. Ask, in one message (adapt the wording, keep it open):

   > In a few lines, in your own words:
   > – what question will these runs answer?
   > – what do you expect to see, and why?
   > – imagine it's three months from now and the campaign failed, or the result
   >   can't be trusted. What went wrong, and what would have shown it early?

   If quotes were found, show them first: *"You said earlier: '…'. Does that still
   stand, or do you want to change it?"* and ask only for what is still missing.
   If no title was given, also ask for a short title.

4. Sort the answer into Question, Prediction and Pre-mortem, keeping the words. If a
   field is missing what it needs, ask one targeted follow-up (three at most overall):

   | Field | Needs | Follow-up, if missing |
   |---|---|---|
   | **Question** | Something you will *know* afterwards, not a task | *"What will you know after it that you don't know now?"* |
   | **Prediction** | A named quantity or a definite outcome, with a value, range, sign or trend; and its basis | *"Which quantity, and roughly where?"* / *"What is that based on?"* |
   | **Pre-mortem** | At least one way it could fail or mislead, and a signal you could look at | *"What would you look at to notice that?"* |

   Whatever is still thin after that is recorded as said, and the missing piece goes
   under **To find out**. That is normal, not a failure.

### Step 2 — Read the setup

Now, and only now, read the project. Look for inputs in `setup/`, `prep/`, `mdp/`,
`scripts/` (and paths the README names), using the detection table and extraction rules in
[references/checks.md](references/checks.md). Look for pilot output in `runs/` and `data/`
(`md.log` `Performance:`, Amber `mdout` ns/day, QM timings).

Write a compact draft of the setup fields and show it:

| Field | Content |
|---|---|
| **System** | molecule(s) and `<system>` id; model (force field, water/solvent, level of theory); conditions |
| **Method** | technique; sampling (length, replicas, windows); software; for a campaign, what varies and what is fixed |
| **Runs** | the set as a count or matrix with its total (*"3 sys × 4 T × 3 rep = 36"*); for a staged plan, the stages and an upper bound |
| **Runs max** | one number: the most runs this note covers |
| **Cost** | GPU-h or core-h, the machine(s), and the basis (pilot speed × planned length × runs, or "no pilot yet") |

Ask: *"This is what I read from your inputs. Is it what you intend?"* The researcher
corrects; their corrections win. Then:

- **Inputs not written yet:** ask, in one message, what they plan for each setup field,
  and record their answer marked *(planned)*. `/preflight check` fills the gap later.
- **No pilot output:** Cost basis is "no pilot yet", and add to **To find out**:
  *"cost and stability: run a short pilot of one member"*.
- **Something they said disagrees with the inputs** (e.g. they predicted for 300 K and
  `ref_t` is 310): say so plainly and ask which is right. This is the most useful thing
  the skill does; do not bury it.
- **No Runs max given:** ask once: *"As one number, what's the most runs this could grow
  to before you'd want to rethink?"* If they would rather not say, leave it out.

### Step 3 — Write the entry

Prepend to `LABNOTEBOOK.md`, immediately after the header block (the first `---` line),
the insertion point `/bitacora` uses. Create the file with the `/bitacora init` header if
it does not exist.

```markdown
## YYYY-MM-DD — Pre-flight: <title>

**Question**: <verbatim>

**Prediction**: <verbatim>

**Pre-mortem**: <verbatim>

**System**: <confirmed>

**Method**: <confirmed>

**Runs**: <confirmed>

**Runs max**: <number>

**Cost**: <confirmed, with basis>

**To find out**: none | <item → how>; <item → how>

**Status**: open

*Question, prediction and pre-mortem in the researcher's own words; setup read from the inputs and confirmed.*
```

Omit **Runs max** if none was given. Mark planned (not yet in the inputs) values with
*(planned)*.

### Step 4 — Report and advise

Two or three lines: the entry was written (date, title). Then **at most two** pieces of
advice, the most useful first, each ending in an easy choice:

- **No pilot yet:** *"A short pilot of one member would give you the real cost and catch
  crashes before the full set. Want to set one up?"*
- **A setup mismatch was found and not resolved:** name it again.
- **New system or method for them** (no earlier note in this notebook mentions it, or they
  said so): *"New ground. Worth showing this note to your supervisor before the full
  campaign (rule 6). If the method is new, reproducing a known result first is the
  quickest way to trust it (rule 2)."*
- **Large campaign:** *"`/council plan` can stress-test the plan if you want a second
  opinion."*

If none applies, say nothing more. Never list the To-find-out items as failures.

---

## Action: `/preflight check [title]`

Compares what an open note says with what the inputs say. **Read-only.** Use it after the
inputs change, after a pilot, or before the full campaign goes out.

1. **Find the note**: the most recent open `## … — Pre-flight:` entry in `LABNOTEBOOK.md`
   (with its amendments), or the one matching the title. None: say so and offer
   `/preflight`.
2. **Identify the engine(s) and inputs** with [references/checks.md](references/checks.md).
   Engine not covered or file ambiguous: ask which file holds the value; never guess.
   Parse text inputs; use a read-only dump tool (`gmx dump`) only when a value exists
   only in a binary, and say so.
3. **Enumerate the runs** the inputs define (run directories, `--array` ranges, loops,
   groupfiles, one input per conformer) and compare with **Runs**: runs present but not in
   the note (**NOT COVERED**), in the note but missing (**MISSING**). Ignore runs already
   finished in `data/`. If `JOBS.md` exists, add the runs recorded under this note against
   **Runs max**.
4. **Compare every concrete claim** in the note (temperature, pressure, salt, length,
   replicas or windows, model, solvent, level of theory, charge and multiplicity, number of
   jobs, cost) with the inputs, plus the cross-checks in the reference. Each run, not one
   representative: report "all 36" when they agree, list outliers otherwise. If pilot
   output exists, extrapolate the cost from it. Also check that the **Prediction** is
   about a quantity the inputs will actually let them compute (e.g. a FES along a CV that
   is not biased or not written out).
   Tolerances: exact for discrete settings; ~1% for parameters; ~20% for derived values,
   marked "≈".
5. **Report**:

```
PRE-FLIGHT CHECK — <title> (<entry date>)
Engines detected: <list>

| Claim in note | Note says | Inputs say (file) | Status |
|---|---|---|---|
| Runs          | 3 sys × 4 T × 3 rep = 36 | 36 run dirs + rep4/ for as4_350K | NOT COVERED: 1 |
| Temperature   | 300 K     | 310 K (setup/md.mdp: ref_t) | MISMATCH |
| Length        | 1 µs      | ≈1.0 µs (nsteps × dt)       | ok |
| Cost          | 40 GPU-h  | ≈65 GPU-h (pilot 92 ns/day) | CHECK |
| Water model   | TIP4P/2005 | not found in inputs        | NOT CHECKED |

Summary: N ok · N mismatch · N to check · N not checked
Runs used (JOBS.md): 24 of 36
```

For a mismatch, which side is wrong is the researcher's call; they change the note or the
input. Offer to add one line under the entry, and add it only on a yes:
`**Checked**: YYYY-MM-DD — N ok, N mismatch, N not checked`.
If the note still has *(planned)* setup values that the inputs now settle, offer to
replace them with the values read (on a yes).

---

## Action: `/preflight amend [title]`

For an open campaign that grows or changes within the **same question** (more replicas,
another condition, longer runs, extra windows). If the question itself changed, say so and
offer a new note instead.

Ask in one message: *what changes, and why (what did the pilot or the first runs show)?*
and *does it change your prediction or your pre-mortem?* ("no" is a full answer). Read the
new runs, total and cost from the inputs and confirm them, as in Step 2. Append below the
entry, after earlier amendments:

```markdown
**Amendment YYYY-MM-DD**: <what and why, verbatim> · Runs: <confirmed> · Runs max: <number> · Cost: <confirmed> · Prediction/Pre-mortem: <verbatim or "unchanged">
```

If the campaign has grown well past what was first planned, the supervisor advice from
Step 4 applies; say it once.

---

## Action: `/preflight close [title]`

The payoff of the whole note: what you predicted next to what you found.

1. If `JOBS.md` still lists running or pending jobs under this note, say so and ask whether
   to close anyway.
2. Look for the results: `/bitacora` entries after the note's date that mention the
   campaign, figures in `analysis/figures/`, and this session. Show the **Prediction**
   verbatim next to what the results say, with pointers (entry date, figure name). If the
   results are not recorded anywhere, ask the researcher what they found.
3. Ask, open: *"How does that compare with what you expected, and what does it tell you?"*
   This is the most valuable question in the skill. Do not answer it for them.
4. Replace `**Status**: open` with `**Status**: closed YYYY-MM-DD` and append:

```markdown
**Outcome**: <what was found, with pointers> · **Against prediction**: <the researcher's answer, verbatim>
```

A closed note covers no new runs.

---

## Notes

- Place in the workflow (Handbook Ch. 4 §4): plan → (`/council plan`) → setup
  (`/gmx-prep`, `/amber-parameterize`, `/plumed-*`, a QM script…) → pilot → **`/preflight`**
  (or before setup, with *(planned)* values) → **`/preflight check`** → submit (you) →
  `/jobs add` → results (`/bitacora`) → **`/preflight close`**.
- The note belongs to the researcher. It is discussed in one-to-ones; it is not graded.
- A run is **covered** when it falls inside the Runs of an open note, with amendments. A
  well-motivated campaign may run for months on one note.
- New engine for `check`: add a section to `references/checks.md`.
- Example notes for guided mode: `references/examples.md`, chosen by the supervisor.
  Never invent examples to fill that file.

## The launch hook (advice only)

`hooks/preflight_gate.py` is a `PreToolUse` hook on Bash. It **never blocks and never asks
for permission**: it only adds advice for the agent to pass on, and normal permission
rules (e.g. `sbatch` asks) are untouched.

It reacts only to **multi-run launches** by the agent (`sbatch --array`, a batch script
with `#SBATCH --array`, `mdrun -multidir`/`-multi`), also inside `ssh host '…'`,
`bash -c` and loops. Single runs pass silently. For a multi-run launch it may advise:

| Situation | Advice |
|---|---|
| No pilot output found in the project (`runs/`, `data/`) | Suggest a short pilot of one member first |
| No open note with a Prediction | Suggest writing one (`/preflight`), two minutes |
| The launch takes an open note past its Runs max (counted from `JOBS.md`) | Ask whether it is still the same question (`/preflight amend`) |

Each piece of advice is given **once** per project, note and kind, then never again; the
record is kept in `~/.claude/preflight-advice.json` (per machine, outside the project). It
only sees commands the agent runs, and fails open and silent (a line on stderr) if it
breaks. Extra launch commands: one regex per line in `~/.claude/preflight-launchers.txt`.

Install once per machine, after `bash install.sh`, in `~/.claude/settings.json`:

```json
"hooks": {
  "PreToolUse": [
    { "matcher": "Bash",
      "hooks": [ { "type": "command", "timeout": 10,
        "command": "python3 ~/.claude/skills/preflight/hooks/preflight_gate.py" } ] }
  ]
}
```
