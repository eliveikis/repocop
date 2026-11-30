---
paths:
  - "specs/changes/todo/**"
---
<!-- managed by template -->

# Change format

How a change in `specs/changes/todo/` is written. Where it lives, how it's named and when it's fixed are in `.claude/rules/specs.md` › Changes.

No title heading: its file name, and the branch it's delivered on, name it. Its sections, in order:

1. `## Requirement` (required):

Must contain a single sentence that explains what new behaviour is being introduced, who the user is (an end user, a developer or agent, a product manager, or code calling an API), and, critically, the reason it is being introduced and why it supports the product goals.

Optionally, more information can be put into the requirement to cover additional goals and high level explanations of the change, including why the current functionality is insufficient. Consider whether this is even necessary, because the preference is to put detail in the Acceptance Criteria and Implementation Notes instead.

2. `## Acceptance Criteria` (required)

A numbered list of outcomes the beneficiary can observe, one per item, so each can be cited by its number. The beneficiary may be a tool or code calling an API.

Should not include:
- the steps of the work
- which tests to write (`.claude/rules/test-policy.md` decides that)
- common spec-agnostic criteria, such as passing the checks
- implementation details which are not important to the target user: technical direction goes in Implementation Notes.

3. `## Out of scope` (optional).

4. `## Implementation Notes` (optional): only when the existing specs, rules and code don't settle the approach, or to record important implementation risks or decisions.

5. `## Open questions` (optional): each with a proposed default marked **→**.
