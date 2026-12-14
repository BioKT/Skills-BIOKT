---
name: jobs
description: Track running and completed simulation jobs in a project's JOBS.md across all machines. Use when checking which jobs are running, recording a newly submitted job, querying SLURM status, or archiving finished runs.
argument-hint: "[add|update|clean]"
allowed-tools: Read, Write, Edit, Glob, Bash
---

# /jobs — Track Jobs in JOBS.md

Create and maintain a JOBS.md file for the current project, tracking
active and completed simulation jobs across all machines.

## Trigger
- `/jobs` — show current JOBS.md (create if absent)
- `/jobs add` — append one or more new job rows (interactive)
- `/jobs update` — check live status of all active jobs and tidy up
- `/jobs clean` — move all struck-through rows to a Completed archive section

---

## File format

Location: `JOBS.md` in the current project root.

Header block (written once on creation; update `Last updated` on every write):
```
# Jobs — <ProjectName>
Last updated: YYYY-MM-DD
```

Table columns:

| Job | Machine | ID | Type | Started | Status | Pre-flight | Notes |
|-----|---------|----|----|---------|--------|------------|-------|

- **Job**: short description of what is running
- **Machine**: host name (rubisco, villin, insulin, calmodulin, agamede, hyperion)
- **ID**: PID nnnnnn or SLURM nnnnnn
- **Type**: `background process` / `array job` / `single job`
- **Started**: date as YYYY-MM-DD
- **Status**: `running` / `pending` / `complete` / `failed` / `killed` / `cancelled`
- **Pre-flight**: the title of the open pre-flight note in `LABNOTEBOOK.md` that covers
  this job, followed by `×N`, the number of the note's runs the job contains (an array
  of 12 → `×12`; a `-multidir` job with 4 replicas → `×4`; a single run → `×1`). `none`
  if no note covers it. See `/preflight` (Handbook Ch. 4, rule 4).
- **Notes**: key parameters, caveats, outcomes

Older JOBS.md files without the Pre-flight column: add it on the next write and fill
existing rows with `—` (unknown; do not guess a note for past jobs).

Finished jobs are struck through with `~~` on every field in their row.

---

## Mode: (no argument)

Read and display the current JOBS.md. If the file does not exist, create
it with the header and an empty table, then confirm to the user.

---

## Mode: add

Ask the user for each required field, or infer from conversation context
if a job was just submitted in this session.

Required: Job, Machine, ID, Type, Pre-flight
Defaults: Started = today (YYYY-MM-DD), Status = running

**Pre-flight**: read the open pre-flight notes in `LABNOTEBOOK.md` (`## … — Pre-flight:`
entries whose `**Status**` is `open`).
- One open note: propose it and ask the user to confirm the job is inside its Runs.
- Several: ask which one covers the job. Never pick one silently.
- None, or the user says none covers it: record `none`. If it is a multi-run job, mention
  once that `/preflight` can write a short note (rule 4); do not insist, and do not repeat
  it for later jobs of the same campaign.
- Then the run count `×N`: infer it from the job (array size, number of `-multidir`
  directories) and confirm with the user.
- **First job under a note** (no earlier row names it): ask whether this is the pilot. If
  yes, write `pilot` in Notes. If no, and the job has several runs, mention once that a
  short pilot of one member would give the real cost first (rule 5); then record as asked.
- If the note has a `**Runs max**` and the runs already recorded under it (rows not
  failed, killed or cancelled) plus this job exceed it, say so: the campaign has grown
  beyond the note and needs `/preflight amend`. Record the job anyway; JOBS.md records
  what ran, it does not gate.

Append the new row to the active table. Update `Last updated`.
If JOBS.md does not exist, create it first.

---

## Mode: update

Check the live status of every non-struck-through row with **exactly one SSH
connection per host**. The hosts rate-limit new SSH logins and lock the
client out for ~10 minutes after a burst, so never open one connection per
job, per command, or per retry.

1. Group the active rows by Machine. Collect the PIDs and SLURM IDs per host
   (for array jobs, the parent ID: `123456` for `123456_[1-12]`).
2. For each host, send one script on stdin, filling in the ID lists
   (space-separated PIDs; comma-separated SLURM IDs) and dropping the PID
   or SLURM block when that list is empty:
   ```bash
   ssh -o BatchMode=yes -o ConnectTimeout=10 <host> 'bash -s' <<'EOF'
   for p in <pid1 pid2 ...>; do
     kill -0 "$p" 2>/dev/null && echo "PID $p running" || echo "PID $p gone"
   done
   squeue -h -u "$USER" -o '%i %t' 2>/dev/null | sed 's/^/SQ /'
   sacct -n -X -P -j <id1,id2,...> --format=JobID,State 2>/dev/null \
     | sed 's/^/SA /'
   EOF
   ```
   `squeue -u $USER` lists all of the user's queued jobs, so an ID that has
   already left the queue cannot make it fail; `sacct` gives the final state
   of the rest within the same connection. Different hosts may be queried in
   parallel; the same host never twice in one update.
3. If a host's connection fails (timeout, refused, `Connection closed`),
   **do not retry**: a retry restarts the lockout. Leave that host's rows
   unchanged, say the host was unreachable, and suggest running
   `/jobs update` again in ~10 minutes.

Status mapping (an `SQ` line wins over an `SA` line for the same job):
- `SQ … R` → running; `SQ … PD` → pending; `SQ … CG` → running (completing)
- not in `SQ`, `SA` state:
  - `COMPLETED` → complete
  - `FAILED`, `TIMEOUT`, `OUT_OF_MEMORY`, `NODE_FAIL` → failed
  - `CANCELLED*` → cancelled
  - no line (e.g. no accounting database on the host) → ask before striking through
- Array jobs: running if any task is in `SQ`; once none is, complete only if
  every task is `COMPLETED`, otherwise report the per-state counts and use
  the worst state (failed > cancelled > complete).
- `PID … running` → running; `PID … gone` → ask the user whether it finished
  or was killed (see Rules), unless the Notes already say.

After checking all rows:
- Update the Status field for jobs still running or pending
- Strike through rows for jobs that have finished (any terminal state)
- Update `Last updated` in the header
- Print a brief summary: X running, Y pending, Z newly finished, W failed
- Then one line per open pre-flight note with jobs in the table: runs recorded against
  its Runs max, e.g. `as4 salt series: 24 of 36 runs (18 complete, 6 running, 2 failed)`.
  Failed, killed and cancelled runs are listed but do not count toward the total.

---

## Mode: clean

Move all struck-through rows out of the active table and into a
`## Completed` section at the bottom of the file. Preserve the rows
verbatim (strikethrough intact). Update `Last updated`.

If a `## Completed` section already exists, append to it rather than
creating a new one.

After cleaning, confirm how many rows were archived and how many active
rows remain.

---

## Rules
- Pre-flight coverage is recorded, never enforced. The `/preflight` advice hook
  (`preflight/hooks/preflight_gate.py`) reads this table to notice when a campaign grows
  past its note's Runs max. Keep the `×N` counts honest.
- Never delete rows — only strike through or archive to Completed
- Infer project name from the current working directory name
- Ask before striking through if a job's disappearance is ambiguous
  (PID gone but no SLURM record — could be a host reboot or crash)
- agamede and hyperion: SLURM only — never attempt direct PID checks
- One SSH connection per host per run, script on stdin (`'bash -s'`), never
  a retry after a failed connection: repeated logins get the client locked out
