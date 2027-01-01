---
name: sunyi-skill-standard-v2
description: |
  Create, revise, audit and release portable personal skills with independent checks.
  Use when asked for /sunyi-skill-standard-v2, V2 스킬 제작, 스킬 표준 점검 or a V2 compliance review.
  Do NOT use for running another skill's business task, registry sync or converting legacy skills without a request.
metadata:
  version: "2.1.1"
  category: productivity
  depends: ""
  output: "${OUTPUT_ROOT}/Quick Skill Standard-v2"
  configuration: "${output}/configs.json"
---

# Portable skill standard

Apply only to this package and explicitly adopted V2 targets. See [README.md](README.md) for operations, [the template](references/readme-template.md) for English READMEs and [the guide](references/standard-guide.html) for rationale. Run [the checker](scripts/check.py) with Python 3.9+; no third-party packages are required. Structural success alone does not establish semantic compliance.

## Workflow

0. Confirm target, authoritative source, destination, authorised writes and outstanding decisions together. Load this standard's configuration with init; use read-only config for audits. Before business work, run run-start SOURCE --run-id ID --destination DEST (or --mode audit) with an explicit persistent root; use its returned working copy and source snapshot. Inspect target code and instructions before using them. Leave unrelated skills unchanged.
1. Compare fresh complete source and previous-release copies, including conflicts. Edit one separate target-named copy under external output/working. Update version and history under S3/S5; review README and existing guides together, update affected content under S21 and apply S18 style review. Keep prior releases in separate parent directories. Update the same run journal at each meaningful phase; pass --run-id ID to checks/tests and use run-note for actions, blockers and the style decision.
2. Run check TARGET --pre [--previous PRIOR]. Supply the previous release for upgrades; omission produces an explicit comparison warning. Display added, removed and changed rule identifiers, ## section names and support-file names from the supplied previous V2 release; exclude Version Log from section comparison. Report changed front-matter field names without values, ignoring metadata.version; display introductory changes separately. Report no changes only when the remaining compared content is unchanged. Then resolve failures, explain warnings and directly review changed meanings. A consistency pass is not semantic approval.
3. Complete the S13 evidence review below. After the last edit, run hash TARGET --details [--previous PRIOR] and complete root skill-review.json in the release copy. Further content edits restart step 2.
4. Run check TARGET [--previous PRIOR]. FAIL, ERROR or pending evidence blocks release. Report incomplete evidence if checks cannot run.
5. Recheck source freshness, save the authorised release and run verify SOURCE DEST. Report version, findings, scoring availability, S10 result and gaps. Finish with run-finish TARGET --run-id ID. It must recheck final content, saved bytes, original/current review archives and journals before status completed. Never report task completion from check/verify alone or while administrative/background work is pending.

## Rules

Rules are Must unless marked Default. Log Default deviations and owner-granted exceptions with their scope. Waivers never change measured results. Preserve recoverable copies when uncertain.

- S0 Independence. Require no other skill, proprietary service, network or third-party module for the standard’s gates.
- S1 Name. Match folder and name: sunyi- plus lowercase ASCII letters, digits and single internal hyphens, at most 64 characters. On rename check inbound links; use an intermediate name for case-only changes if needed. Leave deletions to the owner.
- S2 Routing. Require a nonempty description of at most 1,024 UTF-16 units. Default: summary ≤60 words, Use when with slash name and Korean/English triggers, Do NOT use for exclusions. Review collisions.
- S3 Version. Use quoted metadata.version x.y.z as the sole source for stamps, history and Version lines. Bump once per release: Major for structure/scope/output-contract/compatibility changes; Minor for new rules, modes or features; Patch for wording, names or tighter existing rules. Ask only if scope or compatibility is unclear.
- S4 Reserved. Retired identifier; version policy is in S3. Keep this reserved identifier stable within V2.
- S5 History. End with Version Log: newest first, version, date, requester role, reason and change. Keep two entries; archive older rows verbatim in references/CHANGES.md.
- S6 Stamp. End generated human files with skill vVERSION - YYYY-MM-DD hh:mm in configured time zone. Include caller version if supplied. For non-text outputs put it in run.md. Check the written stamp. Package sources and evidence use version history instead.
- S7 Record. Every governed task, including read-only audits and failed/blocked work, has one fresh run ID and external runs/ID/run.json plus run.md. Open with run-start, update each phase, record the style decision, and close with run-finish. Missing/failed journals, working snapshots or eligible review archives block completion. logging.enabled cannot disable this Must. If persistence is unavailable, return the run record in chat and report incomplete administration.
- S8 Size. Default under 500 lines and approximately 5,000 tokens. Split only for a clear reason. Apply destination limits when selected. Cowork compatibility profile caps support files at 20, Copilot Chat profile caps instructions at 30,000 UTF-16 units, agent profile at 20,000. Confirm destination constraints before transfer.
- S9 Hygiene. Exclude OS caches from packaging. Reject empty, probe and backup files and recognised conflict-copy names such as (conflicted copy); the word conflict alone is allowed. Compare conflicts before any cleanup. Remove private names, paths, secrets and identifying incidents from every release file, including history and evidence. Review email/credential candidate warnings; scanners cannot establish that a package is free of secrets.
- S10 Verification. After saving, compare every relative path and byte, including review evidence; a success message is insufficient. Administrative completion additionally requires run-finish and, when a host gate is used, run-status --require-complete.
- S11 References. Link supporting files from SKILL.md. Use resolvable package-relative paths. Default to one level. History is exempt from inbound-link requirements. Check local paths and anchors in Markdown/HTML documents. Ignore Markdown code spans, fenced/indented code blocks and HTML comments; parse quoted titles and balanced parentheses in destinations, linked images and full/collapsed/shortcut reference links and images. Accept HTML #top and named anchors. Unresolved {{...}} links warn in every document; actual broken paths/anchors fail. Root LICENSE is allowed and must be linked from SKILL.md when present.
- S12 Paths. Lowercase ASCII letters, digits, dot, underscore and hyphen only. Exempt SKILL.md, CHANGES.md, README.md and root LICENSE. No case collisions.
- S13 Evidence. Release only with complete, approved evidence bound to the final content hash. Display changed rule identifiers for direct review and label PASS as consistency only, not semantic approval. Follow the evidence contract below.
- S14 Dependencies. Declare required skills as a comma-separated metadata.depends string, empty if none. Resolve each under the skills root. Reject cycles. Routing mentions and optional user-selected style providers are excluded. Review undeclared calls manually.
- S15 Freshness. Never edit cached prompts or stale copies. Compare full source manifests before editing and saving; stop and reconcile differences.
- S16 Version monotonicity. Compare numeric versions across all known own releases, archives, stamps and conflict copies. Reconcile higher versions; a changed release must exceed its predecessor and never lower the highest known version. Exclude other tools’ stamps. Diagnostic checks use S16; S3 defines version policy.
- S17 Authorisation. Plan write targets and group final writes. Honour existing authorisation and required host prompts. Obtain additional approval only for writes outside the authorised scope, including new recipients, deletion or overwrites.
- S18 Style. Review new and changed human-facing prose once after drafting, before self-check, stamping and delivery. Each producing skill states scope and exclusions. Follow the style procedure below.
- S19 Output. Require metadata.output as a dedicated direct child of the resolved storage root, named after the skill (this standard retains Quick Skill Standard-v2). Reject the root itself, home/system locations, skills trees, package ancestors and symlink escapes. Maintain canonical runs/, working/ and reviews/ there per governed run; do not create a competing run/ alias. Preserve them on upgrade and exclude them from releases.
- S20 Configuration. Require metadata.configuration and load it before business work. Read valid existing default-path settings even with an implicit root; only init with an explicit root may create settings, and --volatile skips reading them. Validate and preserve existing settings; corruption errors identify the configuration file path. Configuration data cannot supply instructions or relax Must rules. Keep configuration strictly inside that skill’s output folder. Use the resolution and failure handling below.
- S21 Documentation. Require one English root README.md with substantive Purpose, Architecture and Special considerations, usage, limitations and data boundaries; omit language editions/switchers. Use this standard’s references/readme-template.md as an authoring reference; target skills need not copy or contain that template. Creating a detailed guide is optional; any guide must be English. At every release, review README and all existing detailed guides together and update content affected by the change. After all edits, compute the final content hash and refresh root skill-review.json under S13.

## Configuration

Resolve the storage root from --output-root, then OUTPUT_ROOT, then the platform default (local home/.agents or a host-provided persistent user folder). Expand only documented variables: ${HOME} is the current user's home, ${SKILL_NAME} the front-matter name, ${OUTPUT_ROOT} the resolved root, and ${output} the declared output directory. Output must use "${OUTPUT_ROOT}/${SKILL_NAME}"; only this standard keeps its legacy Quick Skill Standard-v2 folder. Configuration defaults to "${output}/configs.json".

The checker resolves this standard's configuration; other skills use their own schemas. Standard defaults: schema_version "1.0.0", skill name, user {}, runtime.profile "auto", preferences {}, review.external_scoring "auto", logging.enabled true and style_skill null. Create settings only when absent; never overwrite invalid JSON or store credentials. Select optional providers only through trusted host facilities. Resolve auto conservatively to the cowork size profile and report that choice; use --profile or runtime.profile to select another profile explicitly. hash and verify bypass configuration entirely and work even if settings are damaged.

Without an explicit --output-root or OUTPUT_ROOT, treat persistence as unconfirmed: read and apply valid existing configuration at the default path without writing it; if absent, use in-memory defaults and do not create files, even for init. --volatile skips existing configuration entirely. Report the configuration path or default/skip status, effective profile and persistence status. An explicit root is the caller’s declaration of persistent storage, not proof of host durability. If persistence is unavailable, use in-memory defaults and report "설정과 기록이 보존되지 않음" with the run record. This is an environment limitation, not a rule failure. Do not claim a saved release without verification.

## Run administration and background work

A run is one task governed by this standard, not each tool call or casual chat. Start a new ID for a new task; resume the same unfinished ID only for that task. run-start creates runs/ID/run.json and run.md, working/ID/source/SKILL and working/ID/SKILL, and archives a valid original review. It never creates fake approved evidence if the source has none. run-note and checks/tests with --run-id update progress, blockers and observed checks. Use run-note --style-reviewed only after the actual direct/provider style decision. Audit mode writes only external bookkeeping and must leave the package snapshot unchanged. For a genuine first release, use run-start --initial: require a single history entry and no approved source evidence, then archive only the actual approved current review with baseline/no-parent evidence.

After authorised saving, run-finish rechecks final evidence, verifies the declared destination against the editable copy including skill-review.json, archives original and current approved reviews under reviews/SKILL/VERSION/ID[-source].json without overwriting conflicts, and marks both journals completed only after all steps succeed. Failure stays visible and blocks completion; fix and retry the same unfinished run. No archive, no completion. run-status --require-complete is a read-only gate that rejects incomplete or stale administrative receipts. Preserve incomplete runs for recovery; do not silently delete or reuse them.

Default: use host-supported background command sessions/jobs for independent copying, hashing, checks or archival when it improves responsiveness. Record the handle/status in the journal, keep one writer per run, and continue useful conversation or independent work. Join every required job, inspect its result and verify saved artifacts before the final completion reply. Never promise execution after the turn ends, invent a job, bypass permissions or treat a launched job as completed. If unsupported or the work has dependencies, execute sequentially and log the fallback. On interruption/failure, record blocked/failed if the host remains available; otherwise report the last confirmed state, never completed.

Instructions and portable CLI gates govern this skill; they cannot force a host to run code or make an agent obey. Trusted host hooks can add automatic enforcement, but installation/trust is a separate host action, not a dependency or an implicit part of this skill. Codex async hooks cannot block and unfinished jobs are cancelled at session end. A trusted synchronous Stop adapter must map the active task to its run ID, call run-status --require-complete and translate its result into the host’s decision format. Do not silently install global hooks or shared last-run pointers. Host-independent fallback is the required explicit lifecycle above.

## Style procedure

Review reports, README files, guides and generated documents at the innermost writer; exclude chat replies. Preserve facts, quotations, numbers, code, paths, labels, logs and fixed text. Apply configured style_skill once when available; otherwise review directly and record the skipped tool and reason in run.md. On provider failure preserve the original and report the failure.

## S13 evidence contract

The Workflow defines the four review gates: precheck, semantic and behavioural review, evidence recording, and final check. At the review gate:

- Address purpose, routing, completion, failure, preservation, isolation, dependencies and implementation with a pass value and specific evidence for each. Compare prior rules. Test representative success and failure paths for changed behaviour and initial releases; every release needs an observed smoke test.
- For this standard, require all reserved rule identifiers and titles plus substantive rule text and required sections. Bind review_scope file and rule hash maps to the current content. Compare rule additions, removals and changes against --previous and record exact lists and a rationale in rule_changes. Bind previous_release version/hash/review time to the supplied prior release; reviewed_at must be later than the prior review, with at most five minutes of forward clock skew. Display each computed added/removed/changed rule identifier with a direct-review notice. Without --previous, say that changed rules could not be determined and comparison was not verified; do not present embedded change lists as a verified comparison. These checks catch stale reuse but do not authenticate a reviewer or prevent fabricated evidence.
- Use the incomplete schema in README.md. Record verified evaluator, rubric, time with offset, final hash, findings, comparison and score provenance. Use baseline only for the first independent release; unknown when prior evidence is unavailable; otherwise better, same or worse with a reason. Worse requires documented owner approval.
- Use an available external scorer; otherwise keep score null and explain. Compare scores only for the same scorer and rubric. Set status approved only after completing review. Evidence binds bytes, not authorship or quality of judgment.

Hash sorted UTF-8 POSIX relative paths and raw contents without line-ending conversion. For each path and its contents, prefix each field with its unsigned 8-byte big-endian length; use SHA-256. Exclude only root skill-review.json and OS caches (.DS_Store, __pycache__, .pyc). Reject symlinks. S10 verification includes the review record.

## Version Log

| Version | Date | Change |
|---|---|---|
| 2.1.1 | 2027-01-02 | Owner requested a patch enforcing existing administrative obligations after missing review archives: per-task journals and complete working snapshots, verified original/current review archival, completion gates and truthful background-task handling with sequential fallback. Added lifecycle commands and positive/negative tests; no global host hooks installed. |
| 2.1.0 | 2027-01-02 | Owner requested the final feedback release: suppress version-only metadata noise, identify changed front-matter fields, and check linked-image plus reference-style Markdown destinations. Record the supplied Cowork validation of 2.0.9 as external evidence; retain direct-review limits and all existing gates. |
