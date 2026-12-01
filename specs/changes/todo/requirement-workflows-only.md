## Requirement

A requirement's page, and the requests it sends to the developer's sessions, offer only the skills that take a requirement, each declaring so in its own `SKILL.md`, so the developer is offered only lines that make sense, such as `/implement specs/changes/todo/bulk-import.md` and never `/address-pr-comments specs/changes/todo/bulk-import.md`, and a session is never asked to run a skill on a requirement it can't take.

Today every skill committed at HEAD counts as a workflow, but `address-pr-comments` takes a pull request's number and `draft-requirement` a topic. The Agent Skills standard, which Claude Code and Codex both follow for `SKILL.md`, gives its front matter a `metadata` map for properties of a client's own, which neither agent acts on, so a skill can say what it takes without RepoCop depending on one agent, or on the names of the template's skills.

## Acceptance Criteria

1. A committed skill whose `SKILL.md` front matter holds `input: requirement` under `metadata` is a workflow: a requirement's page gives its line, with its Copy button, and offers it in each live session's form. A committed skill without it appears in neither.
2. A request naming a committed skill that doesn't take a requirement is refused with the reason, as one naming a skill that isn't committed is today.
3. The session's hook hands over a waiting request only when its workflow takes a requirement in the session's checkout, and otherwise drops it, as it drops one whose skill isn't committed there.
4. When a repository has skills committed but none takes a requirement, as when it is behind the template, a requirement's page says so, and that syncing with the template, merging its pull request and pulling the merge into the checkout brings the template's workflows, as it says when no skill is committed at all.
5. The template's `implement`, `review-requirement`, `complete-requirement-review`, `complete-change`, `review-branch`, `address-review` and `open-pull-request` skills declare that they take a requirement, and `address-pr-comments` and `draft-requirement` don't. Once a sync of them is merged and pulled into the checkout, a repository's requirement page offers those seven and neither of the other two.
6. The template's skill conventions say that a skill whose argument is a requirement's path declares `input: requirement`, so a repository's own skill can be offered as a workflow too.

## Out of scope

- Offering a skill that takes something else anywhere in RepoCop, such as `address-pr-comments` on a pull request's card, or `draft-requirement` on a repository's page. Declaring an input leaves room for that.
- A fallback that offers every committed skill in a repository where none declares an input.
- Where RepoCop finds a repository's skills: `codex-workflows`.
- What a session's log records and a requirement's history shows: every skill a session runs, as today.
- Requests to a session whose branch predates the declarations: its hook drops them until the branch has the template's new skills.

## Implementation Notes

- `metadata` is the standard's "map from string keys to string values" that "clients can use … to store additional properties not defined by the Agent Skills spec". As neither agent acts on it, reading it names nothing specific to one agent (`.claude/rules/agents.md`). Check that Claude Code and Codex load, list and run a skill whose front matter has `metadata`, without a warning, and record the versions checked in `specs/repo-template.md`, as its other verified facts are.
- RepoCop reads the field from each skill as committed at HEAD, as it lists the skills now, through `services/git.py`. The hook reads it from the same commit it already checks the skill against.
- RepoCop and the hook read the declaration alike, pinned as `depends-on` is (`.claude/rules/specs.md` › Dependencies): `metadata:` at the start of its own line in the front matter, and `input: requirement` on an indented line under it, unquoted. `input` names one kind. Anything else declares nothing, so its skill isn't offered. One test holds the two readers to the same results, as `tests/test_backlog.py` does for the backlog.
- The field is a contract between a repository's skills and RepoCop: `specs/repo-template.md` › Workflows states it in full and `specs/architecture.md` › Contracts lists it. A decision record says why (`.claude/rules/specs.md` › Decision records), with the alternatives rejected: parsing `argument-hint`, Claude Code's own field; a top-level key outside the standard; a list of names in RepoCop; a naming convention. It weighs the standard's advice to make `metadata` key names "reasonably unique".
- `codex-sessions` has a Codex session's hook take a request "with the same checks": whichever of the two lands second gives the other's hook the declaration check.
- These follow:
  - `specs/architecture.md` (Contracts);
  - `specs/requirements.md` (The developer's agent does the work: which skills are workflows);
  - `specs/sessions.md` (Session requests);
  - `.claude/rules/safety.md` (Requests to sessions: only a workflow that takes a requirement);
  - `specs/repo-template.md` (Workflows);
  - `.claude/rules/skills.md`, in RepoCop and the template.

