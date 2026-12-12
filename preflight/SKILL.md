---
name: preflight
description: Interview the researcher, one open question at a time, to write the pre-flight note (BIOKT Handbook Ch. 4, rule 4) for a calculation in their own words, and later check that note against the actual input files. Works for any engine or method (MD with GROMACS, Amber or OpenMM, enhanced sampling, QM, analysis campaigns). Use before preparing or submitting a new calculation or campaign, when asked for a pre-flight note, or with `check` once inputs exist.
argument-hint: "[title] | check [title] | help"
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
---

# /preflight — The pre-flight note, in the researcher's own words

BIOKT Handbook, Chapter 4, rule 4: before any job runs, the researcher writes down
the question, the system, the method, the expected outcome, the cost and how they
will know it failed. **If they cannot write it, they are not ready to run.**

This skill makes writing the note easy without writing it for them. It asks; the
researcher answers; the skill records the answers verbatim. A note drafted by an
agent always looks complete and tests nothing, so the rules below are not optional.

## Actions

| Invocation | Action |
|---|---|
| `/preflight [title]` | Interview → prepend a dated pre-flight entry to `LABNOTEBOOK.md` |
| `/preflight check [title]` | Compare the most recent (or named) pre-flight entry with the input files; report only |
| `/preflight help` | Print this table and the six fields, then stop |

---

## Ground rules for the interview (all modes that ask questions)

1. **Open questions only.** Ask in plain text, one field at a time. Never offer
   multiple-choice options, example answers, defaults or "something like…" phrasings
   for the six scientific fields. Choosing from the agent's suggestions is not writing.
   (Yes/no questions are fine only for the sign-off triggers in Step 3.)
2. **Do not read the project while interviewing.** Do not open `setup/`, `scripts/`,
   input files, logs or earlier notes before the note is written. The answers must
   come from the researcher's head, not from the `.mdp`, `.in`, driver script or
   route line. (Reading `LABNOTEBOOK.md` only to find where to insert is allowed.)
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

### Step 2 — The six fields

Ask each question in this order, exactly in spirit, one per message. After each
answer, check it against "Needs" and probe if necessary (ground rule 4).

| # | Field | Question to ask | Needs (probe if missing) |
|---|---|---|---|
| 1 | **Question** | What scientific question will this calculation answer? | A question with an answer, not a task. "Run 1 µs of X" → *"What will you know after it that you don't know now?"* |
| 2 | **System** | What exactly are you simulating or computing, and with which model? | The molecular system and its `<system>` identifier; the model (force field, water/solvent, level of theory and basis, coarse-grained model…); the conditions or environment that matter. Probe only for whichever of these is absent. |
| 3 | **Method** | How will you compute it? | The technique; the amount of sampling or work (length, replicas, windows, conformers, points); the software. |
| 4 | **Expect** | What result do you expect, and why? | A named quantity with a value, range or order of magnitude (or a definite qualitative outcome), and its basis: literature, a previous run, physics. *"Which quantity, and in what range?"* / *"What is that expectation based on?"* |
| 5 | **Cost** | How much will it cost, where will it run, and what is that estimate based on? | A number in core-hours or GPU-hours (or wall time × resources), the machine(s), and the basis (pilot, benchmark, scaling). No basis → record it and add *"pilot needed to estimate cost"* to Gaps. |
| 6 | **Failure** | How will you know it failed, or that the result cannot be trusted? | At least one measurable signal with a threshold. Ideally both kinds: technical failure (crash, instability, non-convergence) and a result that ran but cannot be trusted (unconverged sampling, drift between replicas, hysteresis, SCF or geometry not converged). *"Which quantity would you look at, and what value would worry you?"* |

### Step 3 — Sign-off triggers (rule 6)

Ask these three yes/no questions together:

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

**Sign-off**: needed (new method) | not needed

**Gaps**: none | <field: what is missing>; <field: …>

*Pre-flight note written by the researcher via /preflight; answers recorded verbatim.*
```

Follow-up answers are joined to the first answer with a space, still verbatim.

### Step 5 — Report

Say, briefly: the entry was written (date and title), the number of Gaps, and the
sign-off status. Then:

- **Gaps present:** *"Not ready to run yet: <fields>. Fill them in (edit the entry
  yourself or rerun /preflight), or run a pilot first."*
- **No gaps:** *"Next: run a pilot (rule 5), then `/preflight check` once the inputs
  exist, then `/sim-paths` before submitting."*

Do not comment on the scientific quality of the answers. That is for the researcher's
supervisor and `/council plan`.

---

## Action: `/preflight check [title]`

Compares what the note says with what the inputs say. **Read-only:** it never edits
the note or any input file. Its value is catching silent mismatches (wrong temperature,
run length, model, charge, replica count, cost) before the queue does.

### Step 1 — Find the note

Read `LABNOTEBOOK.md` and take the most recent `## … — Pre-flight:` entry, or the one
whose title matches the argument. If none exists, say so and suggest `/preflight`.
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

### Step 3 — Compare

For every concrete claim in the note (temperature, pressure, salt, length or steps,
replicas or windows, model, solvent, level of theory and basis, charge and multiplicity,
number of jobs, cost), extract the matching value from the inputs and compare. Also run
the engine-independent cross-checks in the reference (e.g. a bias temperature equal to
the thermostat temperature; SLURM request × number of jobs against the stated cost).

If pilot outputs exist in `data/` (or the README names them), read the measured speed
or wall time and compare the stated cost against an extrapolation from the pilot.

Tolerances: exact for discrete settings (model, basis, charge, replica count); about
1% for parameters (temperature, pressure, time step); about 20% for derived estimates
(salt concentration from ion counts, cost). Mark derived values with "≈".

### Step 4 — Report

```
PRE-FLIGHT CHECK — <title> (<entry date>)
Engines detected: <list>

| Claim in note | Note says | Inputs say (file) | Status |
|---|---|---|---|
| Temperature   | 300 K     | 310 K (setup/md.mdp: ref_t) | MISMATCH |
| Length        | 1 µs      | ≈1.0 µs (nsteps × dt)       | ok |
| Cost          | 40 GPU-h  | ≈65 GPU-h (pilot 92 ns/day) | CHECK |
| Water model   | TIP4P/2005 | not found in inputs        | NOT CHECKED |

Summary: N ok · N mismatch · N to check · N not checked
Gaps still open in the note: <list or none>
```

- **MISMATCH:** tell the researcher which is wrong is theirs to decide. Either the
  note or the input must change, and the note is edited by them.
- Then ask whether to stamp the entry with one line under it, and add it only on a
  yes: `**Checked**: YYYY-MM-DD — N ok, N mismatch, N not checked (/preflight check)`.
- If everything is ok: *"Next: `/sim-paths` for the target machine, then submit
  yourself and record it with `/jobs`."*

---

## Notes

- Place in the workflow (Handbook Ch. 4 §4): plan → `/council plan` → **`/preflight`**
  → setup (`/gmx-prep`, `/amber-parameterize`, `/plumed-*`, a QM script…) → pilot →
  **`/preflight check`** → sign-off → `/sim-paths` → submit (you) → `/jobs`.
- The note belongs to the researcher. It is reviewed in one-to-ones and is the basis for
  the supervisor's sign-off; it is not graded.
- To support a new engine, add a section to `references/checks.md`. This file does not
  need to change.
