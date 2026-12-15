---
name: draft-requirement
description: Draft a new requirement in specs/changes/todo/ from the conversation so far, in the repository's change format, for the developer to read and commit. Use when asked to draft, write up or capture a requirement, change or change spec, or to turn what was just discussed into one.
argument-hint: "[name or topic]  (defaults to the work the conversation settled)"
allowed-tools: Read, Grep, Glob
---
<!-- managed by template -->

# Draft requirement

Draft a new requirement in `specs/changes/todo/` for `$ARGUMENTS`, a name or a topic. With nothing given, draft the work the conversation so far has settled on. If the conversation hasn't settled what the work is, ask what it should cover, and write nothing yet.

The conversation is the source: what the developer asked for and why, what was decided, and what was ruled out. Write down what it settled, and don't invent what it didn't: a point it left open becomes an open question with a proposed default. Draft only: don't start the work, make a branch, change anything else or commit. A draft is still being shaped, so the developer reads it, edits it and commits it.

## Steps

1. **Read the format and what's already there.** Read `.claude/rules/change-specs.md`, which gives the format, and `.claude/rules/specs.md` for how a change is named, sized and waits on others. Use `specs/index.md` to find the product goals and the specs the work touches, and read the sections it bears on, so the requirement says what's new rather than what's already true, in the terms they use. Skim the parts of the repository it touches. List the changes in `specs/changes/todo/`, and read any the work overlaps or builds on. List the archive only for its names (step 3), without opening its changes: what they delivered is in the specs.
2. **Size it.** If the work won't fit on one branch and one pull request, propose how to split it into separate requirements, and ask before drafting more than one.
3. **Name it.** A short, lower-case, hyphenated name for what it delivers, which no change in `todo/` or the archive has (`.claude/rules/specs.md` › Dependencies says what a change's name is): a change that waits on a name an archived change has counts it as delivered already.
4. **Write it** as `specs/changes/todo/<name>.md`, a new file. List under `depends-on` each change in `todo/` it needs delivered first. Put what the conversation ruled out under Out of scope, an approach it settled that the specs, rules and code don't under Implementation Notes, and what it left open under Open questions.
5. **Report.** End with the new file as a Markdown link, then one line each for any open question, any assumption you made that the conversation didn't settle, and any overlap with another change.
