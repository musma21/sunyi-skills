# Version history

| Version | Date | Change |
|---|---|---|
| 2.0.9 | 2027-01-02 | Owner requested only four patch fixes: S11 Markdown/HTML link false positives and template warnings; section/support-file REVIEW for ordinary skills; damaged-configuration error paths; and S9 conflict-copy filename recognition. Added positive/negative self-tests and refreshed affected documentation and evidence. |
| 2.0.8 | 2027-01-01 | Owner requested a focused feedback patch: display changed rule identifiers and direct semantic-review notices, label PASS as consistency only, read existing default-path configuration without implicit writes, and report configuration source/profile/persistence. V2 remains independent; no rule renumbering or broader secret scanning. |
| 2.0.7 | 2027-01-01 | Owner requested a feedback-driven patch: restored V1-compatible 2.0.4 identifiers, constrained output/configuration paths, made implicit persistence unconfirmed, strengthened rule/evidence and prior-release checks, checked document links/stamps/history, allowed linked LICENSE, decoupled hash/verify from settings and made auto profile conservative. |
| 2.0.6 | 2027-01-01 | Owner requested a patch: merged version downgrade prevention into S3, removed former S15 and shifted former S16–S20 to S15–S19. Clarified that the standard’s README template is an authoring reference, existing README/guides must be reviewed and updated together each release, and final edits require refreshed hash-bound evidence. |
| 2.0.5 | 2027-01-01 | Owner requested a patch optimisation: removed retired S4 and shifted former S5–S21 to S4–S20; condensed workflow, configuration, style and evidence wording; clarified authorisation and optional English guides. Updated checker codes, tests and current documentation together; preserved historical numbering. |
| 2.0.4 | 2027-01-01 | Owner requested English-only README.md and standard-guide.html to reduce file count. Removed the duplicate language edition and navigation; aligned the template, S12/S21 rules and checker while preserving operational guidance and the current HTML design. |
| 2.0.3 | 2027-01-01 | Owner requested the V2 guide be rebuilt using the supplied HTML template while preserving all guide content. Applied theme tokens, document chrome, numbered navigation, rule cards, theme switching and responsive print styling; added current bilingual-rule clarification. |
| 2.0.2 | 2027-01-01 | Owner requested README-en.md and title-level Korean/English navigation in both READMEs and the reusable template. Added bilingual documentation and an explicit filename exception; preserved checking and operational guidance. |
| 2.0.1 | 2027-01-01 | Owner requested a README matching the supplied template: Korean purpose, impact, workflow diagrams, expandable details, file map and quick start. Preserved operating limits and the review schema; applied the owner-selected MIT licence notice. |
| 2.0.0 | 2027-01-01 | Owner requested the first independent portable release with separate settings, four review gates and a required root README. Completed read-only configuration preservation, separate path gates, dependency identity checks and isolated evidence regression tests before release. |

## Rule numbering transition — 2.0.5

Removed retired S4. S0–S3 are unchanged; former S5–S21 now use S4–S20. In particular, Evidence moved from S13 to S12 and save Verification from S10 to S9. Historical entries and archived review records retain their original rule numbers. The owner requested this renumbering as a patch; diagnostic rule identifiers change, while substantive checks and evidence/configuration schemas remain unchanged except removal of the retired-rule guard.

## Rule numbering transition — 2.0.6

Merged former S15 (version downgrade prevention) into S3. Former S16–S20 now use S15–S19. Diagnostic version monotonicity failures now report S3; other validation criteria and evidence/configuration schemas are unchanged. Historical entries and archived review records retain their original numbering.

## Rule compatibility restoration — 2.0.7

Restored 2.0.4/V1 identifiers: S4 reserved, S16 version monotonicity, S18 style, S19 output, S20 configuration, S21 documentation. Historical 2.0.5/2.0.6 rows keep their original numbering. This owner-requested patch tightens existing checks; prior records remain readable as provenance, while new releases need the extended review_scope, previous_release and rule_changes fields.
