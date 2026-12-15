"""
Factory runner (Basic B).

n8n calls this small HTTP service. It does only what n8n cannot do:
check out the repository on branch issue-N, start Claude Code headless with the
task, check the result itself, push the branch and report back:
done, question or stuck.

Start:  uvicorn runner:app --host 127.0.0.1 --port 8000
"""
import os
import re
import signal
import subprocess
import threading
import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# A separate clone that only the runner uses, so the agent never touches your own working copy
REPO_DIR = os.environ.get("FACTORY_REPO", os.path.expanduser("~/factory-workspace/software-factory"))
TIMEOUT_SECONDS = int(os.environ.get("FACTORY_TIMEOUT", 30 * 60))
TEST_CMD = ["python", "-m", "pytest", "chess/tests", "-q"]

# What the agent may do without asking. Everything else is refused in headless mode.
ALLOWED_TOOLS = ",".join([
    "Read", "Edit", "Write", "Glob", "Grep",
    "Bash(python -m pytest:*)",
    "Bash(git status:*)", "Bash(git diff:*)", "Bash(git log:*)",
    "Bash(git add:*)", "Bash(git commit:*)",
    "Bash(ls:*)",
])

app = FastAPI(title="Factory runner")
lock = threading.Lock()
state = {"current": None}   # issue number being built, or None
results = []                # finished results waiting for n8n


class Task(BaseModel):
    number: int
    title: str
    spec: str


def sh(*cmd, check=True):
    r = subprocess.run(cmd, cwd=REPO_DIR, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed: {r.stderr.strip()}")
    return r.stdout.strip()


def prepare_branch(branch):
    """Start from a clean, up-to-date main. Continue on the branch if it already exists (retry / answer)."""
    sh("git", "fetch", "origin")
    sh("git", "checkout", "-f", "main")
    sh("git", "reset", "--hard", "origin/main")
    sh("git", "clean", "-fd")
    if sh("git", "ls-remote", "--heads", "origin", branch):
        sh("git", "checkout", "-B", branch, f"origin/{branch}")
        if subprocess.run(["git", "merge", "origin/main", "--no-edit"], cwd=REPO_DIR).returncode != 0:
            sh("git", "merge", "--abort", check=False)
            raise RuntimeError(f"{branch} has merge conflicts with main. Close the PR, delete the branch and retry.")
    else:
        sh("git", "checkout", "-B", branch)


def build_prompt(task):
    return f"""You are running in HEADLESS mode (see CLAUDE.md).
Work on issue #{task.number}: {task.title}
You are already on the branch issue-{task.number}.

The task: the latest specification and the discussion after it.
Human comments win over the specification.

{task.spec}

Follow CLAUDE.md. Build the task, write and run the tests, and commit on the current branch.
Do not push and do not open a pull request.
End with exactly one STATUS line."""


def run_agent(prompt):
    """Run Claude Code headless. Returns (exit_code, output, error, timed_out)."""
    p = subprocess.Popen(
        ["claude", "-p", "--permission-mode", "acceptEdits", "--allowedTools", ALLOWED_TOOLS],
        cwd=REPO_DIR, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, start_new_session=True,
    )
    try:
        out, err = p.communicate(prompt, timeout=TIMEOUT_SECONDS)
        return p.returncode, out, err, False
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)   # stop the agent and everything it started
        out, err = p.communicate()
        return -1, out or "", err or "", True


def parse_status(text):
    for line in reversed(text.strip().splitlines()):
        m = re.match(r"\s*\**STATUS:\s*(DONE|QUESTION|STUCK)\**\s*:?\s*(.*)", line)
        if m:
            return m.group(1).lower(), m.group(2).strip()
    return "stuck", "The agent did not end with a STATUS line."


def runner_checks(branch):
    """Do not trust the agent: check for a real change and run the tests ourselves."""
    if sh("git", "status", "--porcelain"):
        sh("git", "add", "-A")
        sh("git", "commit", "-m", f"{branch}: changes the agent did not commit")
    commits = int(sh("git", "rev-list", "--count", "origin/main..HEAD"))
    changed = [l.split("\t") for l in sh("git", "diff", "--name-status", "origin/main...HEAD").splitlines() if l]
    flagged = sorted({
        f[1] for f in changed
        if (f[0][0] in "MDR" and "tests/" in f[1]) or f[1].startswith(".github/")
    })
    t = subprocess.run(TEST_CMD, cwd=REPO_DIR, capture_output=True, text=True, timeout=600)
    return {
        "commits": commits,
        "changed_files": [f[-1] for f in changed],
        "flagged_files": flagged,
        "tests_passed": t.returncode == 0,
        "test_output": (t.stdout + t.stderr)[-3000:],
    }


def work(task):
    start = time.time()
    branch = f"issue-{task.number}"
    result = {"number": task.number, "title": task.title, "branch": branch, "summary": ""}
    try:
        prepare_branch(branch)
        code, out, err, timed_out = run_agent(build_prompt(task))
        if timed_out:
            status, detail = "stuck", f"The agent ran for more than {TIMEOUT_SECONDS // 60} minutes and was stopped."
        elif code != 0:
            status, detail = "stuck", f"The agent exited with code {code}: {err.strip()[-500:]}"
        else:
            status, detail = parse_status(out)
        result["summary"] = re.sub(r"\n?.*STATUS:.*\s*$", "", out.strip())[-6000:]

        checks = runner_checks(branch)
        result.update(checks)
        if status == "done" and checks["commits"] == 0:
            status, detail = "stuck", "The agent said DONE, but there is no change in the code."
        elif status == "done" and not checks["tests_passed"]:
            status, detail = "stuck", "The agent said DONE, but the tests fail when the runner runs them."

        if checks["commits"] > 0:
            sh("git", "push", "-u", "origin", branch)   # only the runner pushes
    except Exception as e:  # noqa: BLE001
        status, detail = "stuck", f"Runner error: {e}"

    result.update(status=status, detail=detail, minutes=round((time.time() - start) / 60, 1))
    with lock:
        results.append(result)
        state["current"] = None


@app.get("/health")
def health():
    return {"busy": state["current"] is not None, "current": state["current"]}


@app.post("/task", status_code=202)
def start_task(task: Task):
    with lock:
        if state["current"] is not None:
            raise HTTPException(409, f"Busy with issue #{state['current']}")
        state["current"] = task.number
    threading.Thread(target=work, args=(task,), daemon=True).start()
    return {"started": task.number}


@app.get("/results")
def get_results():
    """n8n asks every minute. Each result is returned once."""
    with lock:
        out = results.copy()
        results.clear()
    return out
