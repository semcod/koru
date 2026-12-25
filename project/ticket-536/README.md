# Ticket 536: Refuse undeclared patch files and truncated new files

- **ID**: ticket-536
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-25

## Goal and scope

Issue #726: Koru promoted a "verified" patch that added a truncated file outside
`ticket.files`, because the verify command matched no test and passed before and
after the patch.

- **Scope.** A ticket that lists files now restricts the patch to them without
  opting in. Directories, `**` patterns, `:line` suffixes and absolute project
  paths are understood. Entries that only say where a finding came from (scan
  reports, `.wup`, `.koru`, `.planfile`, paths outside the project) restrict
  nothing: of 2192 local tickets with files on 2026-12-25, 314 list only a scan
  report. `inputs.strict_files: false` opts out; `true` takes the list literally.
- **New files.** A new `.py`, `.js` or `.mjs` file that does not parse is refused
  before the gate runs. The screen is taken from ticket-531, with its handling of
  diffs without `diff --git` headers corrected.
- **Vacuous gate.** When the gate passed before the patch too, the run logs
  `verify_not_discriminating` and records `verify.discriminating: false`.

Deliberate deviation from #726, point 2: the patch is reported, not refused.
Ticket-531 refused it, which would stop most features and refactorings, whose
tests are green before the change.

SESSION_EXECUTION_AUTHORIZATION: on 2026-12-25 the owner approved holding
PLF-39896 and preparing this corrected version, including the deviation.

## Acceptance criteria

- [x] AC-01: Undeclared targets are refused by default; evidence-only lists restrict nothing.
- [x] AC-02: Unparsable new `.py`, `.js` and `.mjs` files are refused before verification.
- [x] AC-03: A gate that already passed is logged and recorded in the evidence.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.

<!-- ticket-radar:start -->
## Ticket Radar

Initial planned-scope estimate; advisory only, not execution or merge approval.

| Measure | Initial assessment |
| --- | --- |
| Impact score | 64/100 |
| Complexity | L |
| Estimated effort | 66 min |
| Planning budget | 30 min |
| Split recommended | yes |

Diagnostics: RADAR-ACCEPTANCE-MISSING, RADAR-BUDGET-EXCEEDED.
<!-- ticket-radar:end -->
