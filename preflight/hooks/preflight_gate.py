#!/usr/bin/env python3
"""PreToolUse hook (Bash): no job launch without an open pre-flight note.

BIOKT Handbook Ch. 4, rule 4. When the agent is about to launch a job
(sbatch, mdrun, pmemd, ...; also inside `ssh host '...'` or `bash -c`),
look up the project's LABNOTEBOOK.md:

  no open pre-flight note                    -> deny  (run /preflight)
  every open note already at its Runs max
  in JOBS.md                                 -> ask   (the user decides; amend?)
  otherwise                                  -> no decision: normal permission
                                                rules apply. The agent is told
                                                which notes can cover the run,
                                                any gaps or missing sign-off
                                                (fine for a pilot, not for the
                                                campaign), and to /jobs add.

It never returns "allow", so it cannot bypass ask rules such as sbatch.
It only sees commands the agent runs, not the user's own terminal.
On any internal error it fails open (no decision) and says so on stderr.

Extra launch commands: one regex per line in ~/.claude/preflight-launchers.txt,
matched against the start of each command segment.
"""
import json
import os
import re
import shlex
import sys

LAUNCHERS = [
    r"sbatch(?!.*(--test-only|--help|\s-h\b))",
    r"(\S*/)?gmx\w*\s+(-\S+\s+)*mdrun(?!.*\s-h\b)",
    r"(\S*/)?mdrun\w*",
    r"(\S*/)?(pmemd|sander)(\.\w+)*\b",
    r"(\S*/)?(g16|g09)\b",
    r"(\S*/)?orca\s+\S+\.inp",
]
PREFIXES = {"nohup", "time", "nice", "ionice", "exec", "srun", "mpirun",
            "mpiexec", "stdbuf", "taskset", "numactl", "env", "sudo",
            "do", "then", "else", "elif", "if", "while", "until", "!", "{",
            "xargs", "parallel", "watch", "timeout"}
OPS = {";", "&&", "||", "|", "&", "(", ")", ";;", "|&", "&>", ">", ">>", "<", "2>", "2>&1"}
PROJ = re.compile(r"(?:~|/[^\s'\"]*?)/Research/Projects/([^/\s'\"]+)/([^/\s'\"]+)")


def launchers():
    pats = list(LAUNCHERS)
    extra = os.path.expanduser("~/.claude/preflight-launchers.txt")
    if os.path.exists(extra):
        pats += [l.strip() for l in open(extra) if l.strip() and not l.startswith("#")]
    return [re.compile(p) for p in pats]


def strip_prefix(tokens):
    """Drop env assignments, wrappers (nohup, mpirun -np 4 ...) and their options."""
    i = 0
    while i < len(tokens):
        t = tokens[i]
        base = os.path.basename(t)
        if re.match(r"^\w+=", t) or base in PREFIXES:
            i += 1
        elif t.startswith("-") and i > 0 and os.path.basename(tokens[i - 1]) in PREFIXES | {"-np", "-n"}:
            i += 1
        elif re.match(r"^\d+[smhd]?$", t) and i > 0 and (
                tokens[i - 1].startswith("-") or os.path.basename(tokens[i - 1]) in PREFIXES):
            i += 1
        elif t.startswith("-") and i > 0:
            i += 1
        else:
            break
    return tokens[i:]


def split_commands(cmd):
    """Split a shell line into simple commands, respecting quotes."""
    out = []
    lines = cmd.splitlines() or [cmd]
    for line in lines:
        try:
            lex = shlex.shlex(line, posix=True, punctuation_chars=";&|()<>")
            lex.whitespace_split = True
            toks = list(lex)
        except ValueError:          # unbalanced quotes: fall back to the whole thing
            toks = cmd.split()
        cur = []
        for t in toks:
            if t and set(t) <= set(";&|()<>"):
                if t.startswith(">") or t.startswith("<"):
                    cur.append("__REDIR__")
                    continue
                if cur:
                    out.append(cur)
                cur = []
            else:
                cur.append(t)
        if cur:
            out.append(cur)
    # a redirection target is not a command word
    return [[t for i, t in enumerate(c) if t != "__REDIR__" and (i == 0 or c[i - 1] != "__REDIR__")]
            for c in out]


def segments(cmd, depth=0):
    """Yield simple commands, descending into ssh '...' and bash -c '...'."""
    for toks in split_commands(cmd):
        toks = strip_prefix(toks)
        if not toks:
            continue
        head = os.path.basename(toks[0])
        if depth < 3 and head == "ssh":
            rest, j = toks[1:], 0
            while j < len(rest) and rest[j].startswith("-"):
                j += 2 if rest[j] in ("-o", "-p", "-i", "-J", "-l", "-F") else 1
            if j + 1 < len(rest):
                yield from segments(" ".join(rest[j + 1:]), depth + 1)
            continue
        if depth < 3 and head in ("bash", "sh", "zsh") and "-c" in toks:
            k = toks.index("-c")
            if k + 1 < len(toks):
                yield from segments(toks[k + 1], depth + 1)
            continue
        yield " ".join(toks)


def is_launch(cmd):
    pats = launchers()
    for seg in segments(cmd):
        for p in pats:
            if p.match(seg):
                return seg
    return None


def project_root(cmd, cwd):
    m = PROJ.search(cmd)
    if m:
        p = os.path.expanduser(f"~/Research/Projects/{m.group(1)}/{m.group(2)}")
        if os.path.isdir(p):
            return p
    d = os.path.abspath(cwd or os.getcwd())
    while d != os.path.dirname(d):
        if any(os.path.exists(os.path.join(d, f)) for f in ("LABNOTEBOOK.md", "JOBS.md")) \
                or (os.path.exists(os.path.join(d, "README.md"))
                    and (os.path.isdir(os.path.join(d, "setup")) or os.path.isdir(os.path.join(d, ".git")))):
            return d
        d = os.path.dirname(d)
    return None


def notes(root):
    path = os.path.join(root, "LABNOTEBOOK.md")
    if not os.path.exists(path):
        return []
    text = open(path, encoding="utf-8", errors="replace").read()
    out = []
    for block in re.split(r"(?m)^(?=## )", text):
        m = re.match(r"## (\d{4}-\d{2}-\d{2})\s*[—–-]\s*Pre-flight:\s*(.+)", block)
        if not m:
            continue
        status = re.search(r"\*\*Status\*\*:\s*(\w+)", block)
        if status and status.group(1).lower() != "open":
            continue
        gaps = re.search(r"\*\*Gaps\*\*:\s*(.+)", block)
        gaps = gaps.group(1).strip() if gaps else "none"
        need = [x.start() for x in re.finditer(r"Sign-off\**:\s*needed", block)]
        signed = [x.start() for x in re.finditer(r"\*\*Signed off\*\*:", block)]
        unsigned = bool(need) and (not signed or max(signed) < max(need))
        rmax = re.findall(r"Runs max\**:\s*(\d+)", block)
        out.append({"date": m.group(1), "title": m.group(2).strip(),
                    "gaps": None if gaps.lower().startswith("none") else gaps,
                    "unsigned": unsigned,
                    "runs_max": int(rmax[-1]) if rmax else None})
    return out


def runs_used(root, title):
    """Sum the ×N run counts JOBS.md attributes to this note (failed/cancelled excluded)."""
    path = os.path.join(root, "JOBS.md")
    if not os.path.exists(path):
        return 0
    used = 0
    for line in open(path, encoding="utf-8", errors="replace"):
        if not line.startswith("|") or title not in line:
            continue
        if re.search(r"\b(failed|killed|cancelled)\b", line):
            continue
        m = re.search(re.escape(title) + r"\s*×\s*(\d+)", line)
        used += int(m.group(1)) if m else 1
    return used


def decide(cmd, cwd):
    seg = is_launch(cmd)
    if not seg:
        return None
    root = project_root(cmd, cwd)
    if not root:
        return ("ask", f"Pre-flight gate: `{seg[:60]}` launches a job outside any project "
                "folder, so no pre-flight note can cover it (Handbook Ch. 4, rule 4).", None)
    base = os.path.expanduser("~/Research/Projects") + os.sep
    name = root[len(base):] if root.startswith(base) else os.path.basename(root)
    open_notes = notes(root)
    if not open_notes:
        return ("deny", f"Pre-flight gate: no open pre-flight note in {name}/LABNOTEBOOK.md "
                "(Handbook Ch. 4, rule 4). Do not launch. Tell the user to write one with "
                "/preflight (or /preflight amend for an existing campaign), in their own words.", None)
    full, warn = {}, []
    for n in open_notes:
        used = runs_used(root, n["title"])
        if n["runs_max"] is not None and used >= n["runs_max"]:
            full[n["title"]] = f"'{n['title']}' already has {used} of its {n['runs_max']} runs " \
                               "(Runs max) in JOBS.md"
        if n["gaps"]:
            warn.append(f"'{n['title']}' still lists gaps ({n['gaps']})")
        if n["unsigned"]:
            warn.append(f"'{n['title']}' needs sign-off and has no **Signed off** line")
    if len(full) == len(open_notes):
        return ("ask", "Pre-flight gate: " + " · ".join(full.values()) + ". This launch goes "
                "beyond the note: /preflight amend first, or approve if this replaces a failed run.",
                None)
    titles = "; ".join(f"'{n['title']}' ({n['date']})" for n in open_notes if n["title"] not in full)
    ctx = (f"Pre-flight gate: open note(s) in {name} that can cover this: {titles}. Confirm with the "
           "user that this run is inside the Runs of one of them (if not, /preflight amend). After "
           "it starts, record it with /jobs add, giving the note's title and the number of runs it "
           "contains.")
    if warn:
        ctx += (" Also: " + " · ".join(warn) + ". That is fine for the pilot (Handbook Ch. 4, "
                "rule 5); for the campaign itself, stop and tell the user (rules 4 and 6).")
    if full:
        ctx += " Notes already at their Runs max: " + " · ".join(full.values()) + "."
    return (None, None, ctx)


def main():
    try:
        data = json.load(sys.stdin)
        if data.get("tool_name") != "Bash":
            return
        cmd = (data.get("tool_input") or {}).get("command", "")
        res = decide(cmd, data.get("cwd"))
    except Exception as e:  # fail open, but visibly
        print(f"preflight_gate: internal error, not checking: {e}", file=sys.stderr)
        return
    if not res:
        return
    decision, reason, ctx = res
    out = {"hookEventName": "PreToolUse"}
    if decision:
        out["permissionDecision"] = decision
        out["permissionDecisionReason"] = reason
    if ctx:
        out["additionalContext"] = ctx
    print(json.dumps({"hookSpecificOutput": out}))


if __name__ == "__main__":
    main()
