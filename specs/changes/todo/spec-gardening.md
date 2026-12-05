---
depends-on:
  - spec-structure
---

## Requirement

A developer can run one tool on any repository's specs that audits them against the structure the repository sets, and gardens them one spec at a time, so the design stays readable, free of duplication and true to what is built as it grows, without a big cleanup every few months.

The structure in `spec-structure` guides new text. It doesn't find what is already wrong: rules repeated across specs, specs that contradict each other, text at the wrong level, and rules the code no longer keeps. Agents write fast and see only part of the specs, so this builds up quicker than anyone notices by reading. The same need comes up in every repository the template manages.

## Acceptance Criteria

1. Running the audit, on one spec or all of them, gives a report that git ignores. It lists each finding with its spec, its section and what to do about it, worst first.
2. The report gives the size of each spec and each of its sections, and the sentences much longer than the spec's others. These are measures to read, not breaches.
3. The audit finds a rule stated in more than one place, and two specs that contradict each other.
4. It finds a word the glossary owns that a spec defines again, or replaces with another word.
5. It finds text at the wrong level for where it sits, such as how a part works written into a spec that says what it does. It also finds citations of decision records that were superseded or archived.
6. Asked to check a spec against the code, it finds rules the code no longer keeps, and behaviour the code has that no rule states.
7. Each run keeps its totals, so the next report shows what got better or worse since the last one.
8. Given one spec, gardening drafts a change in `specs/changes/todo/` that brings that spec to the structure. The change lists the findings it fixes, and adds, drops and changes no rule.
9. The tool reads the structure from the repository's own rules and knows nothing particular to helix, so another repository can run it unchanged.
10. Neither the audit nor gardening blocks a merge, or edits a spec.

## Out of scope

- Running in CI or in `make check`.
- Fixing what it finds. Each fix is a change of its own, reviewed and delivered like any other.
- Formal deltas, where a change adds, modifies or removes named rules and archiving applies them, as OpenSpec does. Revisit if landing plans written in prose aren't enough.
- Stable ids for single rules.

## Implementation Notes

- Findings come in two kinds. A script counts the measures: sizes, long sentences, glossary links and citations. An agent makes the judgements: repeated rules, contradictions, the level of text, and drift from the code. The script lives beside the skill that runs it (`.claude/rules/principles.md`).
- Checking against the code costs the most, so it runs only for the specs or sections asked for.
- Gardening takes one spec per run, so each change it drafts is small enough to review.
- In helix, `architecture.md` is the first spec to garden. It has 9.7k words and 209 commits since October. Its Godot client section alone is 4.1k words, and it keeps an Open questions section, which `.claude/rules/specs.md` rules out for root design files.

## Open questions

1. Where does the tool live: in RepoCop, the template manager, or in a project of its own? → RepoCop. It already ships the rules and skills that set the structure to every repository. Build and prove it here first, with nothing particular to helix, then move it.
2. Is this one change? → No. Split it when it's reviewed: the measures and the report first, then the agent's judgements and the check against the code, then gardening and the move to RepoCop.
3. When does it run? → On demand at first. Add a schedule once a report is worth reading every week.
