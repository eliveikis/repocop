<!-- managed by template -->

# Changes

A change is a requirement being delivered: what someone needs, why, and how to tell it's done. [todo/](todo/) holds the changes still to deliver, and [archive/](archive/) the delivered ones, as historical records. Each folder is its own list.

## Lifecycle

Each step runs a skill, most of them on the change's path, and you can write the first by hand instead. On the change's own branch you can leave the path out: the skill then works on the branch's requirement ([.claude/rules/specs.md](../../.claude/rules/specs.md) › A branch's requirement).

1. **Propose.** Write the change in `todo/`, named as [.claude/rules/specs.md](../../.claude/rules/specs.md) says, in the format [.claude/rules/change-specs.md](../../.claude/rules/change-specs.md) gives: a product story under Requirement, then Acceptance Criteria, and Out of scope, Implementation Notes and Open questions where needed, and commit it. Or, once you've talked the work through with your agent, run `/draft-requirement` to have it written up from that conversation, then read it, edit it and commit it. Its file name is its name: on its branch, in its pull request, and in the changes that wait for it.
2. **Review.** Run `/review-requirement specs/changes/todo/<change>.md`, then resolve its blocking questions in the file, and review it again, or run `/complete-requirement-review specs/changes/todo/<change>.md` to mark the review complete over the text it then has. From then on the change is fixed: only a human edits it, and only when the work itself changes.
3. **Implement.** Run `/implement specs/changes/todo/<change>.md`, on any branch: it works on the change's branch, which it switches to, or makes off the current one when there's none yet, and starts only once each change it depends on is archived on that branch. It leaves the change as written, and as design decisions are made, it writes each in the spec it belongs to and its mechanism in the work's own docs, and a decision record for each architecturally significant one.
4. **Review the branch.** Run `/review-branch` on the change's branch: Codex reviews its commits against the default branch, read-only, and the review is saved in `.reviews/`. Then `/address-review` weighs its findings against the work and fixes what it should.
5. **Fold in.** When the change is delivered, run `/complete-change specs/changes/todo/<change>.md`. It folds what the change's Requirement and criteria establish that the specs don't say yet into the root design files and area specs, sparingly, at the level [.claude/rules/specs.md](../../.claude/rules/specs.md) sets: not its Implementation Notes, plans or checklists. It also writes any decision record still missing. A reader of `specs/*.md` should never need to read archived changes to understand the current system.
6. **Archive.** The same skill then moves the change to `archive/`, its name stamped with the UTC date and time it was archived, and fixes links to it, in the same PR that completes it.
7. **Open the pull request.** Run `/open-pull-request`: it pushes the branch and opens its pull request, titled and described from the change and the work, or pushes to the one already open. Pushing and opening it each ask you first.

Archived changes are historical records: don't edit them afterwards. Design files are never archived; they are edited in place.

## Dependencies

A change that can't start until others are delivered names them in its front matter:

```markdown
---
depends-on:
  - bulk-import
---
```

How a name matches a change, and when one counts as delivered, is in [.claude/rules/specs.md](../../.claude/rules/specs.md) › Dependencies. To see what can start now, run `specs/changes/backlog.sh`: it checks every change's list and draws `backlog.md` here, a graph of the changes and then the order they can start in. Its header says how to use it.
