# Severity scale

| Severity | Meaning | Blocks merge |
|---|---|---|
| Blocker | Correctness bug, security vulnerability, data loss, breaking compatibility or an unhandled critical failure | Always |
| Major | Design flaw, performance problem at production scale, swallowed failure or missing tests for critical logic | In strict and standard profiles |
| Minor | Worthwhile improvement that does not affect correctness | Never |
| Nit | Polish the author may ignore. Capped at 5 per change by default | Never |
| Question | Needs the author's answer; becomes a Blocker or Major only if the answer reveals a defect | Never until reclassified |
| Praise | Specific, earned recognition of good work | Never |

## Labels and decorations

- Label: one of `issue`, `suggestion`, `question`, `nit`, `praise`, `thought`.
- Decoration: `blocking` or `non-blocking`, plus optional tags such as `security`.
- Blocker is always blocking. Major is blocking in strict and standard profiles.
- Minor, Nit, Question and Praise are non-blocking.
- A finding that blocks must say so in its label/decoration so the author knows (P8).

## Blocking rules

- Any open Blocker blocks, in every profile.
- Any open Major blocks in strict and standard profiles; in lenient it does not.
- Strictness profiles can never switch off security, data-loss or correctness blockers (IR-C3).
- Praise never replaces or hides a blocking finding.
