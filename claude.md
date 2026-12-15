# Instructions for the coding agent

This repository is a small **software factory**. Tasks are GitHub issues. You are the coding agent: you build one task at a time.

## Repository layout

- `chess/` — the product: a chess game for two players on one machine (Python 3.12)
- `chess/tests/` — pytest tests for the game
- `n8n/` — n8n workflows as JSON (the factory's orchestration)
- `runner/` — the runner that starts you in automated mode
- `docs/` — specification template, AI-step prompt, diagrams

Only change `n8n/`, `runner/` or `docs/` if the task is explicitly about the factory.

## Where the task comes from

The task is issue #N. The specification is the **latest comment that starts with `<!-- factory:refine -->`**, plus any human comments after it. Human comments always win over the specification.

Read it with:

```bash
gh issue view N --comments
```

## How to work

1. Work only on the branch `issue-N`. Never commit to `main`.
2. Read the whole specification first, including "Depends on", "Out of scope" and "Open questions".
3. **Ask instead of guessing.** If an open question is unanswered and the answer changes what you build, stop and ask (see "End of every run"). Small details you may decide yourself — write them in the summary.
4. Keep the change small and limited to the task. Do not refactor unrelated code.
5. For every acceptance criterion, write at least one pytest test in `chess/tests/`.
6. **Do not change or delete existing tests** unless the task says so. Never make a test pass by weakening it.
7. Use only the Python standard library (plus pytest for tests) unless the task allows more.
8. Run the tests before you finish:
9. The game must always be runnable with `python -m chess` (chess/__main__.py). If your task changes what the player sees, update it.

   ```bash
   python -m pytest chess/tests -q
   ```

10. Never read or print secrets (`.env`, tokens, SSH keys), never change `.github/`, never merge pull requests.

## Interactive mode (a human started you in VS Code / terminal)

When the tests pass:

1. Commit with a message like `Issue #N: <short title>`.
2. Push the branch: `git push -u origin issue-N`.
3. Open a pull request:

   ```bash
   gh pr create --base main --head issue-N --title "Issue #N: <title>" --body-file pr-body.md
   ```

   Delete `pr-body.md` afterwards; do not commit it.

## Headless mode (the runner started you with `claude -p`)

The task and all comments are already in the prompt. Do not run `gh`; it is not allowed in headless mode.

The runner handles the branch, the push and the pull request. Do **not** push or open a pull request yourself. Commit your work on the current branch and end the run as described below. You cannot ask questions interactively — use `STATUS: QUESTION`.

## Pull request summary

Use this structure (in the PR body, or as your final message in headless mode):

```markdown
Closes #N

## What I did
- ...

## Acceptance criteria
- [x] AC1: ... — tested by `test_...`
- [ ] AC2: ... — not done, because ...

## Decisions I made myself
- ...

## Test result
<output of python -m pytest chess/tests -q>
```

## End of every run

The **last line** of your final message must be exactly one of:

```
STATUS: DONE
STATUS: QUESTION: <one clear question for the human>
STATUS: STUCK: <short reason>
```

- `DONE` — the task is built, tests are written and pass.
- `QUESTION` — you need an answer from the human before you can continue. Commit nothing half-finished that breaks the tests.
- `STUCK` — you cannot finish (missing dependency, tests you cannot make pass, task too big). Explain why.
