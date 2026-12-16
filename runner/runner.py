"""
Factory runner (Basic B + Advanced).

n8n calls this small HTTP service. It does only what n8n cannot do:
check out the repository on branch issue-N, start Claude Code with the task,
check the result itself, commit and push the branch, and report back:
done, question or stuck.

Advanced: the agent runs in its own Docker container on a closed network
(factory-agent-net). It can reach the model through the egress proxy and
nothing else. It never sees .git, the GitHub token or your SSH keys.
Only the runner commits and pushes. The tests also run in a container,
without any network, so the agent's code never runs directly on your machine.

Start:  uvicorn runner:app --host 127.0.0.1 --port 8000
"""
import os
import re
import signal
import subprocess
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# Load runner/.env (CLAUDE_CODE_OAUTH_TOKEN=...). The file is git-ignored.
_env = Path(__file__).with_name(".env")
if _env.exists():
    for _line in _env.read_text().splitlines():
        if "=" in _line and not _line.lstrip().startswith("#"):
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())

# A separate clone that only the runner uses, so the agent never touches your own working copy
REPO_DIR = os.environ.get("FACTORY_REPO", os.path.expanduser("~/factory-workspace/software-factory"))
TIMEOUT_SECONDS = int(os.environ.get("FACTORY_TIMEOUT", 30 * 60))
USE_DOCKER = os.environ.get("FACTORY_DOCKER", "1") == "1"   # FACTORY_DOCKER=0 = Basic B (agent on your machine)
AGENT_IMAGE = os.environ.get("FACTORY_AGENT_IMAGE", "factory-agent")
AGENT_NETWORK = "factory-agent-net"
PROXY = "http://egress:3128"

# Git never runs hooks from the repository: the agent cannot plant code that git would run on your machine.
GIT = ["git", "-c", "core.hooksPath=/dev/null"]

# What the agent may do without asking. No git, no network commands, no gh.
ALLOWED_TOOLS = ",".join([
    "Read", "Edit", "Write", "Glob", "Grep",
    "Bash(python -m pytest:*)",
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
    if cmd[0] == "git":
        cmd = (*GIT, *cmd[1:])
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
        if subprocess.run([*GIT, "merge", "origin/main", "--no-edit"], cwd=REPO_DIR).returncode != 0:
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

Follow CLAUDE.md. Build the task and write and run the tests.
Do not use git: the runner commits and pushes your work.
End with exactly one STATUS line."""


def container(name, network, *command, env=()):
    """docker run with the repository mounted, .git hidden, and as few rights as possible."""
    return [
        "docker", "run", "--rm", "-i", "--name", name,
        "--network", network, *env,
        "-v", f"{REPO_DIR}:/work", "--mount", "type=tmpfs,destination=/work/.git",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--memory", "2g", "--pids-limit", "256",
        *command,
    ]


def agent_command():
    claude = ["claude", "-p", "--permission-mode", "acceptEdits", "--allowedTools", ALLOWED_TOOLS]
    if not USE_DOCKER:
        return claude
    env = ["-e", "CLAUDE_CODE_OAUTH_TOKEN",          # value comes from the runner's environment
           "-e", f"HTTPS_PROXY={PROXY}", "-e", f"HTTP_PROXY={PROXY}",
           "-e", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1"]
    return container("factory-agent", AGENT_NETWORK, AGENT_IMAGE, *claude, env=env)


def run_agent(prompt):
    """Run Claude Code headless. Returns (exit_code, output, error, timed_out)."""
    p = subprocess.Popen(
        agent_command(),
        cwd=REPO_DIR, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, start_new_session=True,
    )
    try:
        out, err = p.communicate(prompt, timeout=TIMEOUT_SECONDS)
        return p.returncode, out, err, False
    except subprocess.TimeoutExpired:
        if USE_DOCKER:
            subprocess.run(["docker", "kill", "factory-agent"], capture_output=True)
        os.killpg(p.pid, signal.SIGKILL)   # stop the agent and everything it started
        out, err = p.communicate()
        return -1, out or "", err or "", True


def run_tests():
    """Run the tests ourselves. In Docker: in a container without any network."""
    cmd = ["python", "-m", "pytest", "chess/tests", "-q"]
    if USE_DOCKER:
        cmd = container("factory-tests", "none", AGENT_IMAGE, *cmd)
    try:
        t = subprocess.run(cmd, cwd=REPO_DIR, capture_output=True, text=True, timeout=600)
        return t.returncode == 0, (t.stdout + t.stderr)[-3000:]
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", "factory-tests"], capture_output=True)
        return False, "The tests ran for more than 10 minutes and were stopped."


def parse_status(text):
    for line in reversed(text.strip().splitlines()):
        m = re.match(r"\s*\**STATUS:\s*(DONE|QUESTION|STUCK)\**\s*:?\s*(.*)", line)
        if m:
            return m.group(1).lower(), m.group(2).strip()
    return "stuck", "The agent did not end with a STATUS line."


def runner_checks(task, branch):
    """Do not trust the agent: the runner commits, checks for a real change and runs the tests itself."""
    if sh("git", "status", "--porcelain"):
        sh("git", "add", "-A")
        sh("git", "commit", "-m", f"Issue #{task.number}: {task.title}")
    commits = int(sh("git", "rev-list", "--count", "origin/main..HEAD"))
    changed = [l.split("\t") for l in sh("git", "diff", "--name-status", "origin/main...HEAD").splitlines() if l]
    flagged = sorted({
        f[1] for f in changed
        if (f[0][0] in "MDR" and "tests/" in f[1]) or f[1].startswith(".github/")
    })
    passed, test_output = run_tests()
    return {
        "commits": commits,
        "changed_files": [f[-1] for f in changed],
        "flagged_files": flagged,
        "tests_passed": passed,
        "test_output": test_output,
    }


def work(task):
    start = time.time()
    branch = f"issue-{task.number}"
    result = {"number": task.number, "title": task.title, "branch": branch, "summary": ""}
    try:
        prepare_branch(branch)
        code, out, err, timed_out = run_agent(build_prompt(task))
        if timed_out:
            status, detail = "stuck", f"The agent ran for more than {TIMEOUT_SECONDS} seconds ({TIMEOUT_SECONDS / 60:g} min) and was stopped."
        elif code != 0:
            status, detail = "stuck", f"The agent exited with code {code}: {err.strip()[-500:]}"
        else:
            status, detail = parse_status(out)
        result["summary"] = re.sub(r"\n?.*STATUS:.*\s*$", "", out.strip())[-6000:]

        checks = runner_checks(task, branch)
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
    return {"busy": state["current"] is not None, "current": state["current"], "docker": USE_DOCKER}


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
