# ADR-045: A skill declares that it takes a requirement in the standard's `metadata`

**Status:** accepted · **Date:** 2026-12-01

## Context

A requirement's page offers the repository's workflows, as the line that runs each in the developer's own agent and in a form that asks one of the requirement's live sessions to run one (ADR-041). Until now every skill committed at HEAD counted as a workflow, but not every skill takes a requirement: the template's `address-pr-comments` takes a pull request's number and `draft-requirement` a topic. So the page offered lines that make no sense, such as `/address-pr-comments specs/changes/todo/bulk-import.md`, and a session could be asked to run a skill on a requirement it can't take.

RepoCop must tell which skills take a requirement without depending on one agent (`specs/product.md` › Design pillars), or on the names of the template's skills, since a repository adds its own. The session's hook, which hands a request over with only sh, awk and git, must tell the same from the session's checkout.

The Agent Skills standard, which Claude Code and Codex both follow for `SKILL.md`, gives its front matter a `metadata` field: a "map from string keys to string values" that "clients can use … to store additional properties not defined by the Agent Skills spec". Neither agent acts on it, and both load, list and run a skill that has it without a warning (`specs/repo-template.md` › Workflows).

## Decision

- **A skill that takes a requirement says so** in its `SKILL.md` front matter, as `input: requirement` under `metadata`. A skill without it isn't a workflow: a requirement's page doesn't offer it, RepoCop refuses a request that names it, and the session's hook drops one.
- **`input` names one kind of argument.** `requirement` is the only kind so far. Another, such as a pull request, can be declared the same way once something offers skills that take it.
- **RepoCop and the hook read it alike, in a pinned form**, as `depends-on` is read: `metadata:` at the start of its own line in the front matter, and `input: requirement` on a line indented under it, unquoted. Anything else declares nothing. Neither parses it as YAML, though RepoCop could: the hook can't, and a skill RepoCop offers must be one the hook hands over. One test holds the two readers to the same results.
- **Every repository is told to declare it.** The template's skill conventions say a skill whose argument is a requirement's path declares it, so a repository's own skill can be a workflow too.

## Consequences

- A repository behind the template offers no workflows on a requirement's page until a sync of the declaring skills is merged and pulled into its checkout, and the page says so. A request to a session whose branch predates the declarations is dropped by its hook until the branch has them.
- Listing the workflows reads each committed skill's file: a second git call beside the listing.
- A skill whose front matter declares it in a form YAML accepts but the pinned form doesn't, such as a quoted value, isn't offered. The skill conventions show the form to copy.

## Alternatives rejected

- **Parsing `argument-hint`**, Claude Code's own field. It is free text written for a person, so reading a kind from it is a guess, and it is one agent's, which ties RepoCop to that agent.
- **A top-level key outside the standard**, such as `input: requirement` beside `name`. The standard defines the top-level fields and sets `metadata` aside for clients' own; a key of RepoCop's beside them steps outside it, and an agent's later version may warn about it or refuse the skill.
- **A list of names in RepoCop**, the template's seven. It couples RepoCop to the template's skill names, and leaves out a repository's own skills.
- **A naming convention**, such as a prefix on the skills that take a requirement. It renames skills developers type every day, and a name is a poor place for a property.
- **A key unique to RepoCop**, such as `repocop-input`, as the standard advises that `metadata` key names be "reasonably unique" to avoid conflicts. It would name the product that reads it in every repository's skills, when what it says is the skill's own: what it takes. The conflict it guards against is unlikely here: it needs another client reading `input` from the same skills with another meaning, and even then RepoCop offers only a skill whose `input` is `requirement`.
