# Specification template

The AI step in n8n rewrites every rough idea into this template, so the coding agent always gets the same information.

```markdown
## Title
<short imperative title, e.g. "Add castling">

## Goal
<What to build, in 1–3 sentences.>

## Why
<Why the task exists — the value for the player or for the factory.>

## Depends on
- <#N title> — or "None"

## Scope
### In scope
- <...>
### Out of scope
- <... things the agent must NOT do in this task>

## Constraints
- Python 3.12, standard library only unless stated otherwise
- Game code lives in `chess/`, tests in `chess/tests/` (pytest)
- Do not change existing tests unless this task says so
- <task-specific constraints>

## Acceptance criteria
- [ ] AC1: Given <state>, when <action>, then <checkable result>
- [ ] AC2: ...

## Test plan
- Automated: <which pytest tests to add>
- Manual: <one concrete thing to try, e.g. "run `python -m chess` and ...">

## Open questions
1. <question> — Assumption if not answered: <assumption>
```

## Design choices (for the report)

- **Fixed sections** → the agent always knows where to look; n8n and the runner can parse it.
- **Why** → helps the agent choose between solutions when the spec is silent.
- **Depends on** → makes task order explicit (opponents need rules, rating needs statistics).
- **Out of scope** → stops the agent from "helpfully" building more than asked.
- **Constraints** incl. "do not change existing tests" → the first line of defence against the agent making tests pass by editing them.
- **Given/When/Then acceptance criteria** → each one maps to a test, so the result can be checked, not trusted.
- **Open questions with an assumption** → the human sees what the AI would guess and can correct it before the agent builds.
