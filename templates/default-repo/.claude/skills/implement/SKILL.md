---
name: implement
description: Implement a requirement end-to-end on its own branch — put itself on that branch, plan, build each piece with its check written first, verify with the repo's check command, and summarize. Use when asked to implement a change in specs/changes/todo/.
argument-hint: "[path-to-requirement.md] [scope note]  (defaults to the branch's requirement)"
metadata:
  input: requirement
---
<!-- managed by template -->

# Implement

Implement: `$ARGUMENTS`

With no path, implement the branch's requirement: the change in `specs/changes/todo/` the branch belongs to (`.claude/rules/specs.md` › A branch's requirement). If it belongs to none, say so, ask for the path, and change nothing.

## Preconditions (stop and report if any fail, changing nothing)

- The requirement file exists.
- `git status --porcelain --branch --untracked-files=all`, your first command, lists nothing but the requirement file itself, so nothing unrelated comes onto its branch. Its first line, `## <branch>`, names the current branch.

## Its branch

Work on the requirement's branch, named by the requirement's name (`.claude/rules/specs.md` › A branch's requirement). Pick it before reading or planning anything, from the current branch the precondition's status named, and start your reply with the requirement, the branch and which of these you did, such as `Implementing bulk-import.md on bulk-import, made off main.`:

1. **The current branch**, when it belongs to the requirement: stay on it.
2. Else **its existing branch**, named exactly the requirement's name, here (`git rev-parse --verify --quiet refs/heads/<name>`) or on `origin` as last fetched (`git rev-parse --verify --quiet refs/remotes/origin/<name>`). When another worktree has it checked out (`git worktree list --porcelain`), stop, name that worktree, and change nothing. Else switch to it: `git switch <name>`.
3. Else **a new branch** by that name, made off the current branch: `git switch -c <name>`.

Never work on the repository's default branch (`git rev-parse --abbrev-ref origin/HEAD` names it as `origin/<branch>`): if the branch picked is that one, stop and change nothing.

Never start before the work the requirement builds on is on the branch picked: each name in its `depends-on` (`.claude/rules/specs.md` › Dependencies) must match a change archived on that branch. List those with `git ls-tree --name-only <ref> -- specs/changes/archive/`, where `<ref>` is `HEAD` in 1 and 3, and in 2 `refs/heads/<name>`, or `refs/remotes/origin/<name>` when only `origin` has it. If any doesn't match, stop, change nothing, and name each one and the branch that lacks it.

Make both checks before you switch or make a branch. If a switch is refused, report git's reason and stop.

## Process

1. **Understand.** Read the requirement, `CLAUDE.md`, and the rules in `.claude/rules/` that apply to the work. Use `specs/index.md` to find the authoritative specs the work touches, and read the sections it bears on. Identify the acceptance criteria still to meet, narrowed by the scope note if one was given. Judge what's already met from the repo itself, such as existing tests, not from marks in the change. If the requirement contradicts itself, the specs, or what's already in the repo in a way you can't settle, stop and ask a specific question instead of guessing. If the behaviour it brings fits none of the area specs and it doesn't say where that goes, ask the developer which spec it goes in (`.claude/rules/specs.md` › Area specs).
2. **Plan.** Write a short numbered plan: files to touch, how each step will be checked, and the AC it satisfies. If the remaining work is too large to deliver well in one run, plan a coherent slice that later work builds on, and say what remains.
3. **Check first.** Don't run the check command before you start: the work before this leaves it green. Before building a piece, write the check that shows it's done: automated where `.claude/rules/test-policy.md` says a test is worth it (in code, a failing test: make it pass, then refactor), otherwise a named manual check (tone, accuracy, how a piece reads or looks). While building, run only the tests the piece touches; the full check runs once, in step 5.
4. **Keep it small.** Follow the repo's existing patterns. Don't add dependencies, abstraction layers or other new structure, or anything out of scope (see the spec's scope boundaries).
5. **Verify.** Run the check command documented in `CLAUDE.md` (e.g. `make check`) until it is fully green, and make the manual checks from step 3. Don't claim success on a partial run. If the repo documents no check command, say so.
6. **Record.** Don't edit or move the requirement file: it's the human's statement of the work. If it proves wrong or incomplete, say what should change in your report. When a design decision was made or changed, write it down right away, so the specs never lag the work, at each of the levels `.claude/rules/specs.md` › What a spec says sets: the decision in the spec it belongs to, and its mechanism in the work's own docs. A feature's behaviour goes in the area spec it belongs to, never in `specs/architecture.md`. If the choice is architecturally significant, also write a decision record (`.claude/rules/specs.md` › Decision records). A criterion counts as met only when a test or a concrete manual step demonstrates it. When every criterion is met, say the change is fully delivered.
7. **Self-review.** Before committing, read the whole diff (`git diff HEAD`, and any new files) against `.claude/rules/principles.md` and the rules whose `paths` cover the files it touches. Tests can't catch most of what they say. Fix what breaks them, re-run the check command if you change anything, and say in the report what you checked and fixed.
8. **Commit** the change once it is done, as `.claude/rules/commits.md` says: one commit, with an imperative subject (`Add worktree path containment check`, `Draft the pricing section`) and a body that says why.

## Final report

- The branch the work is on
- Each acceptance criterion: met, with the test or manual check that shows it, or not yet, and why
- What was deliberately left out or deferred
- Check result, with the test count if the repo has tests, and the manual checks made
- Self-review: what the diff was read against, and what that fixed
- Open questions or risks for the human
