---
paths:
  - ".claude/skills/**"
---
<!-- managed by template -->

# Skill conventions

- A skill doesn't require, name or recommend another skill: which runs when is the orchestrator's job (`.claude/rules/principles.md` › Parts don't sequence each other).
- A skill whose argument is a requirement's path declares so in its front matter, so it is offered as a workflow to run on a requirement: `metadata:` on a line of its own, and under it, indented by spaces and unquoted, `input: requirement`.

  ```yaml
  metadata:
    input: requirement
  ```
