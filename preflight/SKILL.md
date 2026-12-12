---
name: preflight
description: Interview the researcher, one open question at a time, to write the pre-flight note (BIOKT Handbook Ch. 4, rule 4) for a single calculation or a whole campaign of runs in their own words, amend it as the campaign grows, and later check that note against the actual input files. Works for any engine or method (MD with GROMACS, Amber or OpenMM, enhanced sampling, QM, analysis campaigns). Use before preparing or submitting a new calculation or campaign, when asked for a pre-flight note, or with `check` once inputs exist.
argument-hint: "[title] | check [title] | amend [title] | close [title] | help"
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
---

# /preflight — The pre-flight note, in the researcher's own words

BIOKT Handbook, Chapter 4, rule 4: before any job runs, the researcher writes down
the question, the system, the method, the expected outcome, the cost and how they
will know it failed. **If they cannot write it, they are not ready to run.**

**One note per question, not per job.** A note may cover a single calculation or a
whole campaign: every run that answers the same question with the same protocol
(e.g. 3 systems × 4 temperatures × 3 replicas, a set of umbrella windows, a conformer
screen). The note lists the runs it covers and stays **open** until the campaign is
closed. Runs inside that set need no new note; growing the set needs an amendment;
a new question needs a new note.

This skill makes writing the note easy without writing it for them. It asks; the
researcher answers; the skill records the answers verbatim. A note drafted by an
agent always looks complete and tests nothing, so the rules below are not optional.

## Actions

| Invocation | Action |
|---|---|
| `/preflight [title]` | Interview → prepend a dated pre-flight entry to `LABNOTEBOOK.md` |
| `/preflight check [title]` | Compare the most recent (or named) open pre-flight entry with the input files, run by run; report only |
| `/preflight amend [title]` | Extend an open note (more runs, another condition, longer runs) with a dated amendment, same interview rules |
| `/preflight close [title]` | Mark a note closed when the campaign is finished or abandoned |
| `/preflight help` | Print this table and the fields of the note, then stop |

---

## Ground rules for the interview (all modes that ask questions)

1. **Open questions only.** Ask in plain text, one field at a time. Never offer
   multiple-choice options, example answers, defaults or "something like…" phrasings
   for the note's fields. Choosing from the agent's suggestions is not writing.
   (Closed questions are fine only for single-or-campaign in Step 1 and the sign-off
   triggers in Step 3.)
2. **Do not read the project while interviewing.** Do not open `setup/`, `scripts/`,
   input files, logs or earlier notes before the note is written. The answers must
   come from the researcher's head, not from the `.mdp`, `.in`, driver script or
   route line. (Reading `LABNOTEBOOK.md` to find where to insert, or the note being amended or
   closed, is allowed.)
3. **Record verbatim.** Write the answer exactly as given. Fix obvious typos at most.
   Do not rephrase, expand, add units, translate jargon or "improve" anything.
4. **Probe vagueness, never fill it.** If an answer misses what the field needs (see
   the table), ask one targeted follow-up that names what is missing, without
   proposing content. At most **two** follow-ups per field; then record what was
   said and list the field under **Gaps**.
5. **"I don't know" is a valid answer.** Record it as given and list the field under
   **Gaps**. Do not supply the answer, hint at it, or look it up.
6. **Stay method-neutral.** Never assume MD or a particular engine. Ask about "the
   model", "the calculation", "the run(s)", not about force fields, mdp files or
   GPUs unless the researcher has already said so.

---

## Action: `/preflight [title]`

### Step 1 — Context (no reading of inputs)

- Confirm the project directory (cwd should be the project root, with `README.md`).
  If not, ask for it.
- If no title was given, ask: *"In a few words, what should this pre-flight be
  called?"* Use it verbatim as the entry title.
- Ask: *"Is this a single calculation, or a campaign of related runs?"* This only sets
  the wording of the questions below (e.g. "the runs" instead of "the run"); the fields
  and the rules are the same.

### Step 2 — The fields

Ask each question in this order, exactly in spirit, one per message. After each
answer, check it against "Needs" and probe if necessary (ground rule 4). For a
campaign, the "Needs" in italics apply as well.

| # | Field | Question to ask | Needs (probe if missing) |
|---|---|---|---|
| 1 | **Question** | What scientific question will this calculation answer? | A question with an answer, not a task. "Run 1 µs of X" → *"What will you know after it that you don't know now?"* |
| 2 | **System** | What exactly are you simulating or computing, and with which model? | The molecular system and its `<system>` identifier; the model (force field, water/solvent, level of theory and basis, coarse-grained model…); the conditions or environment that matter. Probe only for whichever of these is absent. |
| 3 | **Method** | How will you compute it? | The technique; the amount of sampling or work (length, replicas, windows, conformers, points); the software. *Campaign: what varies across the runs and what is held fixed.* |
| 4 | **Expect** | What result do you expect, and why? | A named quantity with a value, range or order of magnitude (or a definite qualitative outcome), and its basis: literature, a previous run, physics. *"Which quantity, and in what range?"* / *"What is that expectation based on?"* *Campaign: the expected trend or difference across the set, not only one value.* |
| 5 | **Cost** | How much will it cost, where will it run, and what is that estimate based on? | A number in core-hours or GPU-hours (or wall time × resources), the machine(s), and the basis (pilot, benchmark, scaling). No basis → record it and add *"pilot needed to estimate cost"* to Gaps. *Campaign: the total, and per run or per unit (window, replica, condition).* |
| 6 | **Failure** | How will you know it failed, or that the result cannot be trusted? | At least one measurable signal with a threshold. Ideally both kinds: technical failure (crash, instability, non-convergence) and a result that ran but cannot be trusted (unconverged sampling, drift between replicas, hysteresis, SCF or geometry not converged). *"Which quantity would you look at, and what value would worry you?"* *Campaign: also a signal across runs (replicas that disagree, an outlier condition, poor window overlap) and what you would do: rerun one, stop all.* |
| 7 | **Runs** | Which runs does this note cover? | A set someone else could count: listed, or as a matrix (*"3 systems × 4 T × 3 replicas = 36"*), with the total. If the plan is staged or adaptive (pilot first; extra windows where overlap is poor), the stages and an **upper bound**. *"What is the most this could grow to before you would come back and amend the note?"* Single calculation: "one" is a full answer. Then ask: *"As one number, what is the most runs this note covers?"* and record it as **Runs max** (see Notes: the hook and `/jobs` count against it). |

### Step 3 — Sign-off triggers (rule 6)

Ask these three yes/no questions together (for a campaign, "batch" is the Runs total):

- Is this a **new system** for you (not run before in this project)?
- Is it a **method** you have not used before on your own?
- Is it **larger than the batch you have agreed** with your supervisor?

If any answer is yes: **Sign-off** = `needed (<which triggers>)`. Add: *"Discuss with
your supervisor before submitting. For a larger campaign, run `/council plan` on the
plan and bring its report."* If the method is new to them, also add the rule 2 reminder:
*"First reproduce a known result (a tutorial or published case)."*
Otherwise **Sign-off** = `not needed`.

### Step 4 — Write the entry

Prepend to `LABNOTEBOOK.md`, immediately after the header block (the first `---`
separator line), the same insertion point `/bitacora` uses. If the file does not
exist, create it with the `/bitacora init` header first.

```markdown
## YYYY-MM-DD — Pre-flight: <title>

**Question**: <verbatim>

**System**: <verbatim>

**Method**: <verbatim>

**Expect**: <verbatim>

**Cost**: <verbatim>

**Failure**: <verbatim>

**Runs**: <verbatim>

**Runs max**: <number, as the researcher gave it>

**Status**: open

**Sign-off**: needed (new method) | not needed

**Gaps**: none | <field: what is missing>; <field: …>

*Pre-flight note written by the researcher via /preflight; answers recorded verbatim.*
```

Follow-up answers are joined to the first answer with a space, still verbatim.

After the supervisor signs off (rule 6), the researcher adds, or asks the agent to add,
one line under the entry: `**Signed off**: YYYY-MM-DD <supervisor>`. The agent never adds
it on its own initiative.

Amendments (see `/preflight amend`) are appended below the entry, newest last, so the
note reads as a history of the campaign.

### Step 5 — Report

Say, briefly: the entry was written (date and title), the number of Gaps, and the
sign-off status. Then:

- **Gaps present:** *"Not ready to run yet: <fields>. Fill them in (edit the entry
  yourself or rerun /preflight), or run a pilot first."*
- **No gaps:** *"Next: run a pilot (rule 5), then `/preflight check` once the inputs
  exist, then `/sim-paths` before submitting."* For a campaign: *"The pilot can be one
  member of the set; the rest follow once it checks out. Every run in Runs is covered
  by this note while it stays open."*

Do not comment on the scientific quality of the answers. That is for the researcher's
supervisor and `/council plan`.

---

## Action: `/preflight check [title]`

Compares what the note says with what the inputs say. **Read-only:** it never edits
the note or any input file. Its value is catching silent mismatches (wrong temperature,
run length, model, charge, replica count, cost) before the queue does.

### Step 1 — Find the note

Read `LABNOTEBOOK.md` and take the most recent **open** `## … — Pre-flight:` entry
(including its amendments), or the one whose title matches the argument. If none exists, say so and suggest `/preflight`.
If the note lists Gaps, say so first. The check still runs, but the gaps stay open.

### Step 2 — Identify the method and its inputs

Look in `setup/` and `scripts/` (and any paths the README names) for input files, and
identify the engine(s) from their extensions and contents, using the detection table
in [references/checks.md](references/checks.md). Several may apply at once (e.g.
GROMACS + PLUMED + SLURM).

- **Engine covered by the reference:** use its extraction rules.
- **Engine not covered, or files ambiguous:** ask the researcher which file holds each
  parameter the note mentions. Never guess a value. List what could not be checked.
- **Prefer text inputs.** Parse files as text; do not run the simulation or QM code.
  A read-only dump tool (e.g. `gmx dump`) may be used only if a value exists solely in
  a binary file. Say when it was used.

### Step 3 — Enumerate the runs

Build the set of runs the inputs actually define: run directories (`-multidir`,
`rep*/`, `T*/`, `win*/`), SLURM `--array` ranges, loops in submission scripts, groupfiles,
one input per conformer. Compare it with **Runs** (and amendments): the count, the
matrix, and any run present in the inputs but not in the note (**NOT COVERED**) or in the
note but missing from the inputs (**MISSING**). Do not ask about runs already finished
in `data/`; they were covered when they ran.

If `JOBS.md` exists, add the progress from its Pre-flight column: runs recorded under this
note (not failed, killed or cancelled) against **Runs max**, and any rows marked `none` or
`—` that look like they belong to this campaign (list them; do not reassign them).

### Step 4 — Compare

For every concrete claim in the note (temperature, pressure, salt, length or steps,
replicas or windows, model, solvent, level of theory and basis, charge and multiplicity,
number of jobs, cost), extract the matching value from the inputs and compare. Also run
the engine-independent cross-checks in the reference (e.g. a bias temperature equal to
the thermostat temperature; SLURM request × number of jobs against the stated cost).

If pilot outputs exist in `data/` (or the README names them), read the measured speed
or wall time and compare the stated cost against an extrapolation from the pilot.

For a campaign, compare **each run**, not one representative: the settings that should be
fixed must be identical across runs, and the ones that vary must take exactly the
values the note gives. Report a claim once when all runs agree ("all 36") and list
only the outliers otherwise.

Tolerances: exact for discrete settings (model, basis, charge, replica count); about
1% for parameters (temperature, pressure, time step); about 20% for derived estimates
(salt concentration from ion counts, cost). Mark derived values with "≈".

### Step 5 — Report

```
PRE-FLIGHT CHECK — <title> (<entry date>)
Engines detected: <list>

| Claim in note | Note says | Inputs say (file) | Status |
|---|---|---|---|
| Runs          | 3 sys × 4 T × 3 rep = 36 | 36 run dirs + rep4/ for as4_350K | NOT COVERED: 1 |
| Temperatures  | 280, 300, 320, 350 K | all as stated; as4_320K/rep2 300 K | MISMATCH: 1 run |
| Temperature   | 300 K     | 310 K (setup/md.mdp: ref_t) | MISMATCH |
| Length        | 1 µs      | ≈1.0 µs (nsteps × dt)       | ok |
| Cost          | 40 GPU-h  | ≈65 GPU-h (pilot 92 ns/day) | CHECK |
| Water model   | TIP4P/2005 | not found in inputs        | NOT CHECKED |

Summary: N ok · N mismatch · N to check · N not checked
Runs used (JOBS.md): 24 of 36 · Sign-off: needed, not yet recorded
Gaps still open in the note: <list or none>
```

- **MISMATCH:** tell the researcher which is wrong is theirs to decide. Either the
  note or the input must change, and the note is edited by them.
- Then ask whether to stamp the entry with one line under it, and add it only on a
  yes: `**Checked**: YYYY-MM-DD — N ok, N mismatch, N not checked (/preflight check)`.
- If everything is ok: *"Next: `/sim-paths` for the target machine, then submit
  yourself and record it with `/jobs`."*

---

## Action: `/preflight amend [title]`

For an open note whose campaign needs to grow or change within the **same question**:
more replicas, another condition, longer runs, extra windows past the stated bound.
If the question itself changes, say so and run `/preflight` for a new note instead.

Interview under the same ground rules, one open question at a time:

1. *What changes, and why?* (needs: what the pilot or the first runs showed)
2. *Which runs does this add or change?* (needs: a countable set and the new total), then
   *"As one number, what is the new most runs this note covers?"*
3. *What does it add to the cost?*
4. *Does it change what you expect, or how you would know it failed?* ("no" is a full answer)

Then ask the large-batch sign-off question again against the new total. Append below the
entry (after any earlier amendments):

```markdown
**Amendment YYYY-MM-DD**: <what changes, why, verbatim> · Runs: <verbatim> · Runs max: <number> · Cost: <verbatim> · Expect/Failure: <verbatim or "unchanged"> · Sign-off: needed (larger batch) | not needed
```

## Action: `/preflight close [title]`

If `JOBS.md` still lists running or pending jobs under this note, say so first and ask
whether to close anyway. Then ask *"In one line, how did it end?"* and
replace `**Status**: open` with `**Status**: closed YYYY-MM-DD: <verbatim>`. A closed note
covers no new runs. Pointing to the `/bitacora` entries with the results is the
researcher's choice, not the skill's.

---

## Notes

- Place in the workflow (Handbook Ch. 4 §4): plan → `/council plan` → **`/preflight`**
  → setup (`/gmx-prep`, `/amber-parameterize`, `/plumed-*`, a QM script…) → pilot →
  **`/preflight check`** → sign-off → `/sim-paths` → submit (you) → `/jobs`.
- A run is **covered** when it falls inside the Runs of an open note (with amendments).
  Anything that checks for a pre-flight before a launch should use this, not the note's
  age: a well-motivated campaign may run for months on one note.
- The note belongs to the researcher. It is reviewed in one-to-ones and is the basis for
  the supervisor's sign-off; it is not graded.
- To support a new engine, add a section to `references/checks.md`. This file does not
  need to change.

## The launch hook

`hooks/preflight_gate.py` is a `PreToolUse` hook on Bash. When the agent is about to
launch a job (`sbatch`, `mdrun`, `pmemd`/`sander`, `g16`, `orca`, also inside
`ssh host '…'`, `bash -c`, loops and `xargs`), it finds the project (a
`~/Research/Projects/<Category>/<Project>` path in the command, else the working
directory) and reads `LABNOTEBOOK.md` and `JOBS.md`:

| Situation | Result |
|---|---|
| No open pre-flight note | **Blocked**; the agent is told to have the user run `/preflight` |
| Every open note already has its Runs max in JOBS.md | **Asks the user** (amend, or a rerun of a failed run) |
| Launch outside any project folder | **Asks the user** |
| Otherwise | Normal permission rules (e.g. `sbatch` still asks). The agent is told which notes can cover the run, any gaps or missing sign-off (fine for a pilot, not for the campaign), and to `/jobs add` afterwards |

It never auto-approves anything, only sees commands the agent runs (not your own
terminal), and fails open with a message if it breaks. Compiling inputs (`grompp`,
`tleap`) and read-only commands are not gated. Extra launch commands: one regex per line
in `~/.claude/preflight-launchers.txt` (e.g. `python\s+\S*run_openmm\S*\.py`).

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
