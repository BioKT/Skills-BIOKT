#!/usr/bin/env python3
"""PreToolUse hook (Bash): advice, never a gate, before a multi-run launch.

BIOKT Handbook Ch. 4, rules 4 and 5. When the agent is about to launch
several runs at once (sbatch --array, a batch script with #SBATCH --array,
mdrun -multidir / -multi; also inside `ssh host '...'`, `bash -c`, loops),
it looks at the project and may add advice for the agent to pass on:

  no pilot output in runs/ or data/          -> suggest a short pilot first
  no open pre-flight note with a Prediction  -> suggest /preflight
  launch takes the open note past Runs max   -> same question? /preflight amend

Single runs pass silently. Each piece of advice is given once per project,
note and kind (record in ~/.claude/preflight-advice.json), then never again.

It NEVER returns a permission decision: no deny, no ask, no allow. Normal
permission rules apply untouched. It only sees commands the agent runs.
On any internal error it stays silent apart from one line on stderr.

Extra launch commands: one regex per line in ~/.claude/preflight-launchers.txt,
matched against the start of each command segment.
"""
import datetime
import json
import os
import re
import shlex
import sys

STATE = os.path.expanduser("~/.claude/preflight-advice.json")
EQUIL = re.compile(r"^(em|min\w*|nvt|npt|eq\w*|heat\w*)$", re.I)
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


def segments(cmd, depth=0, remote=False):
    """Yield (simple command, is_remote), descending into ssh '...' and bash -c '...'."""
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
                yield from segments(" ".join(rest[j + 1:]), depth + 1, True)
            continue
        if depth < 3 and head in ("bash", "sh", "zsh") and "-c" in toks:
            k = toks.index("-c")
            if k + 1 < len(toks):
                yield from segments(toks[k + 1], depth + 1, remote)
            continue
        yield " ".join(toks), remote


# ---------------------------------------------------------------- run counting

def count_array(spec):
    """Number of tasks in a SLURM --array spec: '0-11%4', '1,3,5', '0-10:2'."""
    n = 0
    for part in spec.split("%")[0].split(","):
        m = re.fullmatch(r"(\d+)(?:-(\d+)(?::(\d+))?)?", part.strip())
        if not m:
            return 0                                  # unknown, but an array
        a, b, s = int(m.group(1)), m.group(2), int(m.group(3) or 1)
        n += 1 if b is None else len(range(a, int(b) + 1, s))
    return n


def brace_count(tok):
    m = re.search(r"\{(\d+)\.\.(\d+)\}", tok)
    if m:
        return abs(int(m.group(2)) - int(m.group(1))) + 1
    m = re.search(r"\{([^{}]*,[^{}]*)\}", tok)
    return len(m.group(1).split(",")) if m else 1


def count_in_text(text):
    """Runs a command or script launches: None if one, 0 if several but unknown, else N."""
    text = re.sub(r"\\\n", " ", text)               # join continued lines
    m = (re.search(r"--array[= ](\S+)", text)
         or re.search(r"(?:^|\s)(?:sbatch|#SBATCH)\b[^\n]*?\s-a\s+(\S+)", text))
    if m:
        return count_array(m.group(1))
    m = re.search(r"-multidir[ \t]+((?:[^\s-]\S*[ \t]*)+)", text)
    if m:
        toks = m.group(1).split()
        if any("*" in t or "$" in t for t in toks):
            return 0
        n = sum(brace_count(t) for t in toks)
        return n if n > 1 else None
    m = re.search(r"-multi\s+(\d+)", text)
    if m:
        return int(m.group(1)) if int(m.group(1)) > 1 else None
    return None


def runs_in(seg, remote, cwd):
    n = count_in_text(seg)
    if n is not None or remote or not re.match(r"sbatch\b", seg):
        return n
    # sbatch <opts> script: read the script's #SBATCH lines and its mdrun line
    for tok in shlex.split(seg)[1:]:
        if tok.startswith("-"):
            continue
        path = os.path.join(cwd or os.getcwd(), os.path.expanduser(tok))
        if os.path.isfile(path):
            try:
                return count_in_text(open(path, errors="replace").read(200_000))
            except OSError:
                return None
        break
    return None


# ---------------------------------------------------------------- the project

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
                    and os.path.isdir(os.path.join(d, "setup"))):
            return d
        d = os.path.dirname(d)
    return None


def notes(root):
    """Open pre-flight notes: title, whether it has a Prediction, Runs max."""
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
        pred = re.search(r"\*\*(?:Prediction|Expect)\*\*:[ \t]*(\S.*)", block)
        rmax = re.findall(r"Runs max\**:\s*(\d+)", block)
        out.append({"title": m.group(2).strip(), "prediction": bool(pred),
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


def has_pilot(root, max_files=3000):
    """Any finished-run output with a speed line under runs/ or data/."""
    seen = 0
    for top in ("runs", "data"):
        base = os.path.join(root, top)
        for d, dirs, files in os.walk(base):
            if d[len(base):].count(os.sep) >= 5:
                dirs[:] = []
            # equilibration is not a pilot of the production protocol
            dirs[:] = [x for x in dirs if not EQUIL.match(x)]
            for f in files:
                if not (f.endswith(".log") or f.startswith("mdout") or f.endswith(".out")):
                    continue
                seen += 1
                if seen > max_files:
                    return True                       # too much to scan: assume yes
                try:
                    with open(os.path.join(d, f), "rb") as fh:
                        fh.seek(0, 2)
                        fh.seek(max(0, fh.tell() - 16384))
                        tail = fh.read().decode("utf-8", "replace")
                except OSError:
                    continue
                if re.search(r"Performance:|ns/day|TOTAL RUN TIME|Elapsed time", tail):
                    return True
    return False


# ---------------------------------------------------------------- advice

def load_state():
    try:
        return json.load(open(STATE))
    except (OSError, ValueError):
        return {}


def save_state(state):
    try:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        tmp = STATE + ".tmp"
        json.dump(state, open(tmp, "w"), indent=1, sort_keys=True)
        os.replace(tmp, STATE)
    except OSError as e:
        print(f"preflight_gate: could not save advice record: {e}", file=sys.stderr)


def advise(cmd, cwd):
    """Return advice text for a multi-run launch, or None."""
    pats = launchers()
    launch = None
    for seg, remote in segments(cmd):
        if any(p.match(seg) for p in pats):
            n = runs_in(seg, remote, cwd)
            if n is not None:
                launch = (seg, remote, n)
                break
    if not launch:
        return None
    seg, remote, n = launch
    root = project_root(cmd, cwd)
    if not root:
        return None
    what = f"{n} runs" if n else "several runs"
    open_notes = notes(root)
    items = []                                        # (key, text)

    if not has_pilot(root):
        where = (" (I only looked on this machine; a pilot on the remote host would not show)"
                 if remote else "")
        items.append(("pilot", f"This launches {what} and I found no pilot output in runs/ or "
                      f"data/{where}. Suggest a short pilot of one member first: it gives the real "
                      "cost (ns/day) and catches crashes before the whole set runs (rule 5)."))
    if not any(x["prediction"] for x in open_notes):
        items.append(("note", f"No open pre-flight note with a prediction for this project. "
                      "Suggest writing one with /preflight before the full campaign: the question, "
                      "what they expect and a quick pre-mortem, about two minutes (rule 4)."))
    if len(open_notes) == 1 and open_notes[0]["runs_max"] and n:
        x = open_notes[0]
        used = runs_used(root, x["title"])
        if used + n > x["runs_max"]:
            items.append((f"grow:{x['title']}", f"With these {n}, '{x['title']}' would reach "
                          f"{used + n} runs; the note planned at most {x['runs_max']}. Ask whether "
                          "it is still the same question (/preflight amend) or a rerun of failed "
                          "runs (fine as it is)."))

    state = load_state()
    today = datetime.date.today().isoformat()
    note_key = open_notes[0]["title"] if len(open_notes) == 1 else "-"
    fresh = []
    for kind, text in items:
        key = f"{root}|{note_key}|{kind}"
        if key not in state:
            state[key] = today
            fresh.append(text)
    if not fresh:
        return None
    save_state(state)
    return ("Pre-flight advice (pass this on to the user in a line or two, as a suggestion; "
            "do not block, insist or repeat it, and go ahead if they say so): " + " · ".join(fresh))


def main():
    try:
        data = json.load(sys.stdin)
        if data.get("tool_name") != "Bash":
            return
        cmd = (data.get("tool_input") or {}).get("command", "")
        ctx = advise(cmd, data.get("cwd"))
    except Exception as e:  # fail open and quiet
        print(f"preflight_gate: internal error, no advice: {e}", file=sys.stderr)
        return
    if ctx:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "additionalContext": ctx}}))


if __name__ == "__main__":
    main()
