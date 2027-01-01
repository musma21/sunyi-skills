# sunyi-skill-standard-v2

A shared standard for creating, revising and releasing personal skills. Rules and checking code live in the skill package; personal settings and work records live outside it. Checks require only the Python 3.9+ standard library. The operator reviews meaning and style that automated checks cannot assess.

```mermaid
flowchart LR
    A["Operator<br/>AI or person"] -->|Read rules and workflow| B["Skill<br/>SKILL.md · checker · guide"]
    A -->|Load and preserve| C["Configuration<br/>External configs.json"]
    A -->|Save work and records| D["Output<br/>Working copies · runs · results"]
    B -->|Check working copy| D
```

[Purpose](#purpose) · [Impact](#impact) · [Skill at a glance](#skill-at-a-glance) · [Contents](#contents) · [Quick start](#quick-start) · [Special considerations](#special-considerations) · [Security](#security) · [License](#-license)

## Purpose

- Apply consistent naming, versioning, review and storage criteria. See S0–S21 in [SKILL.md](SKILL.md) for the full rules.
- Preserve personal settings and work records when replacing a skill or moving it to another environment.
- Record what was checked by separating prechecks, semantic and behavioural review, formal evidence and final checks.

## Impact

```mermaid
flowchart LR
    subgraph Before["Easy to miss in review"]
        A["Content differs from review records"]
        B["Personal settings inside the skill"]
        C["Completion based only on a save message"]
    end
    subgraph After["What this standard checks"]
        D["Review evidence bound to final bytes"]
        E["Settings and records outside the skill"]
        F["Full file comparison after saving"]
    end
    A --> D
    B --> E
    C --> F
```

<details>
<summary>Impact in detail</summary>

| What the skill checks | What you gain |
|---|---|
| Standard-library checks without required skill dependencies | Run basic checks without a specific repository or proprietary scorer. |
| A content hash covering rules, README, checker and guide | Content changes invalidate earlier review evidence. |
| External Output and configuration paths | Personal settings and results stay out of the release. |
| Post-save comparison including the review record | Confirm that the working copy and saved release match. |

</details>

## Skill at a glance

```mermaid
flowchart LR
    A["0 · Confirm scope and configuration"] --> B["1 · Edit a fresh complete copy"]
    B --> C["2 · Structural precheck"]
    C --> D["3 · Review meaning and behaviour<br/>Write hash and evidence"]
    D --> E["4 · Final check including S13"]
    E --> F["5 · Save and compare under S10"]
```

<details>
<summary>Tasks and completion conditions by step</summary>

| STEP | Task | Completion condition |
|---|---|---|
| 0 | Confirm target, source, destination and authorised writes; read configuration. | Required decisions and write targets are known. For audits, read configuration without changing it. |
| 1 | Compare fresh complete copies and edit a separate working copy. | Version, history and human documentation match the changes. |
| 2 | Run `check TARGET --pre`. | Structural checks excluding S13 pass; warnings are reviewed. |
| 3 | Review meaning and behaviour; write the final hash and `skill-review.json`. | Evidence based on actual observations is bound to the final content. |
| 4 | Run `check TARGET`. | Final checks including S13 pass. |
| 5 | Save to the authorised destination and run `verify SOURCE DEST`. | Every relative path and byte matches, including review evidence. |

Step numbers match the Workflow in [SKILL.md](SKILL.md). Any content edit restarts the precheck. Do not release after a failure or while review is pending.

</details>

## Contents

| Item | File | Description |
|---|---|---|
| Execution rules | [SKILL.md](SKILL.md) | Invocation and exclusion scope, S0–S21, workflow, current version and history. |
| Instructions | [README.md](README.md) | Purpose, structure, usage and limitations in English. |
| README template | [readme-template.md](references/readme-template.md) | Reusable English README structure. |
| Rule guide | [standard-guide.html](references/standard-guide.html) | English explanations of rule rationale and application. |
| Checker | [check.py](scripts/check.py) | Structural checks, configuration handling, hashing, save verification and built-in tests. |
| Formal review evidence | [skill-review.json](skill-review.json) | Release hash, semantic and behavioural review, comparison and limitations. |

> Download the folder and open the guide in a browser to read it offline. README diagrams require a viewer that supports Mermaid.

### Architecture

Skill holds reusable rules and checking code; Configuration holds user and environment settings; Output holds working copies and records. Settings and results stay outside the release. An AI or person conducts and records the review; the checker verifies structure and evidence consistency.

| Component | Default location | Management principle |
|---|---|---|
| Skill package | `~/.agents/skills/sunyi-skill-standard-v2/` | Store verified release files. |
| Output | `~/.agents/Quick Skill Standard-v2/` | Preserve when replacing the skill. |
| Configuration | `configs.json` under Output | Initialise only when absent; preserve existing values. |
| Working copies | `working/<task ID>/<skill name>/` under Output | Edit separately from the source. |
| Run records | `runs/<run ID>/run.md` under Output | Record inputs, versions, checks, failures, outstanding work and style review. |
| Personal review history | `reviews/<skill name>/<version>/` under Output | Preserve earlier evidence and detailed observations. |

<details>
<summary>Architecture flow by number</summary>

| No. | Flow | Workflow step |
|---|---|---|
| 1 | Confirm the request and authorised scope; resolve `metadata.configuration`. | 0 |
| 2 | Compare the complete source and edit an external working copy. | 1 |
| 3 | Check the working copy's structure, paths, version and dependencies. | 2 |
| 4 | Review meaning and behaviour; write the hash and formal evidence. | 3 |
| 5 | Confirm the binding between current content and review evidence. | 4 |
| 6 | Compare all saved files with the working copy and report the result. | 5 |

</details>

## Quick start

### Prerequisites

- Python 3.9 or later. No additional Python packages are required.
- Keep the skill folder named `sunyi-skill-standard-v2`.
- Prepare an external folder for configuration, results and run records. The examples use `~/.agents` as the storage root.

### Steps

1. Initialise configuration from the folder containing this README. Existing configuration is preserved.
2. Run the built-in tests.
3. Run the final check, including formal review evidence for the installed release.

```sh
python3 -BS scripts/check.py init --output-root "$HOME/.agents"
python3 -BS scripts/check.py self-test --output-root "$HOME/.agents"
python3 -BS scripts/check.py self-check --output-root "$HOME/.agents"
```

Use `config` to read settings without changing them, or `self-check --pre` for structural checks excluding S13. Passing a precheck does not mean final review or task administration is complete. Check/verify alone never establish completion; close the run and archive evidence first. Checks with `--previous` display added, removed or changed rule identifiers, `##` section names and supporting-file names as `REVIEW` notices, including ordinary skills without numbered rules. Section comparison excludes Version Log. Changed front-matter fields are identified by name, such as `description` or `metadata.output`, without printing their values. The version-only `metadata.version` field is excluded; introductory changes are reported separately. No changes is reported only when remaining fields, sections, introduction and supporting bytes are unchanged; Version Log and the generated review record are excluded. Notices compare declared rule text; supporting-file or code changes can still affect meaning and require review. Read changed meanings directly and update actual review evidence. `PASS structural and evidence consistency checks` establishes structural and record consistency, not semantic correctness.

<details>
<summary>Reviewing another V2 skill</summary>

TARGET is the working copy, PRIOR is the previous release of the same skill, and DEST is the saved copy. Omit `--previous PRIOR` for a first release. Compare only previous releases of the same V2 skill; V1 is independent and is not a comparison target.

```sh
python3 -BS scripts/check.py check TARGET --pre --previous PRIOR --output-root "$HOME/.agents"
# Review meaning and behaviour; record actual observations.
python3 -BS scripts/check.py hash TARGET --details --previous PRIOR
# Copy the binding draft into TARGET/skill-review.json; complete actual review evidence.
# For a first release, omit --previous PRIOR here too.
python3 -BS scripts/check.py check TARGET --previous PRIOR --output-root "$HOME/.agents"
python3 -BS scripts/check.py verify TARGET DEST
```

</details>

## Run administration

Each task governed by this standard opens a new run before business work. The canonical folders are `runs/`, `working/` and `reviews/`; there is no separate `run/` alias. Read-only audits still keep external records and snapshots. Failed work remains recorded and cannot be reported complete. The configuration flag `logging.enabled` does not disable required administrative evidence.

```sh
python3 -BS scripts/check.py run-start SOURCE --run-id TASK-ID --destination DEST --output-root "$HOME/.agents"
# Use the returned working path as TARGET and the returned source snapshot as PRIOR.
python3 -BS scripts/check.py check TARGET --pre --previous PRIOR --run-id TASK-ID --output-root "$HOME/.agents"
python3 -BS scripts/check.py run-note --run-id TASK-ID --note "Observed results and actual style decision" --style-reviewed --output-root "$HOME/.agents"
# Complete semantic/behavioural review and skill-review.json, then save only to the authorised DEST.
python3 -BS scripts/check.py run-finish TARGET --run-id TASK-ID --output-root "$HOME/.agents" --profile cowork
python3 -BS scripts/check.py run-status --run-id TASK-ID --require-complete --output-root "$HOME/.agents"
```

Replace TASK-ID with a fresh lowercase ID, or omit it from run-start to generate one. For a genuine first release use `run-start SOURCE --initial`: the source must have one history entry and no approved review; final evidence must be baseline with no parent, and no prior approval is invented. For an audit use `run-start SOURCE --mode audit`; no destination is written, and the working snapshot must remain unchanged. Pass `--run-id` to check/self-test to record their outcome. Use run-note for progress, failures and host job handles. `run-finish` does not publish or copy a package to DEST: it verifies the authorised save, approved evidence, original/current review archives and final journals. Both run.json and run.md must say completed. `run-status --require-complete` revalidates the receipt without repairing missing artifacts. Archive conflicts are preserved and block completion.

```text
Quick Skill Standard-v2/
├── runs/<id>/run.json + run.md
├── working/<id>/source/<skill>/  (original snapshot)
├── working/<id>/<skill>/         (editable copy)
└── reviews/<skill>/<version>/<id>[-source].json
```

Administrative copying, checks and archival may run in supported background sessions while useful conversation continues. Jobs must be recorded and joined; final completion waits for their results and saved-file verification. A run has a single journal writer; independent runs have separate IDs. Sequential execution is the required fallback. This does not promise post-turn execution or install a daemon. Codex async hooks cannot block and unfinished jobs are cancelled at session end. A trusted synchronous Stop adapter must select the current run ID and translate the gate result into the host decision format. No host settings are changed by this package. See the [official hook documentation](https://learn.chatgpt.com/docs/hooks). Portable commands and instructions cannot prevent someone from bypassing them; trusted host enforcement is an optional additional layer.

## Special considerations

V2 is independent of V1. Existing V2 identifiers remain stable: S4 is reserved, S16 covers version monotonicity, S18 style, S19 output, S20 configuration and S21 documentation. Historical records retain their original numbering.

README.md is required and written in English. A detailed guide such as standard-guide.html is optional and, when provided, is written in English. Keep one README.md without a separate language edition or language switcher. At every release, review README and existing detailed guides together and update affected content. The template belongs to this standard and is an authoring reference; target skills do not need to copy it. After all edits, compute the final content hash and refresh root skill-review.json.

The owner supplied an independent Cowork report for 2.0.9: its 125 self-tests and comparison with 2.0.8 passed, and no adoption-blocking issue was found. This is reported external evidence for 2.0.9; it does not establish execution of 2.1.0 in Cowork.

This standard applies to its own package and targets whose owner explicitly adopts V2. It does not automatically modify or convert legacy V1 or other personal skills.

- **Storage roots and boundaries:** Resolve paths using `--output-root`, then `OUTPUT_ROOT`, then the local `~/.agents` default. The default does not establish persistence: without an explicit argument or environment variable, an existing valid default-path configuration is read without modification; if absent, defaults stay in memory and no file is created, even by `init`. A non-preservation notice distinguishes loaded settings from defaults because persistence remains unconfirmed. An explicit root declares the caller’s persistent storage choice; host durability is not inferred from writability. Output must be its dedicated direct child named after the skill; this standard keeps `Quick Skill Standard-v2`. Reject home/system roots, `skills/` trees, the root itself and symlink escapes. Configuration must be strictly inside that output folder. Do not append the output folder name to `--output-root`.
- **Configuration preservation:** Only `init` with an explicit root creates missing configuration. Check commands do not change settings. Readable existing configuration is applied even with an implicit or read-only root, with a notice that names the loaded file and unconfirmed preservation. Every settings-aware command reports the source/default/skip status and effective profile on stderr; a CLI profile overrides stored preferences without changing them. Invalid JSON or schema errors identify the configuration file path and preserve the file. `hash` and `verify` never load configuration, so damaged settings do not block them.
- **Unavailable persistence:** `--volatile` uses in-memory defaults without reading existing settings. If the tool reports ‘설정과 기록이 보존되지 않음’ (settings and records are not preserved), include the run record in the conversation and do not claim a saved release.
- **Operator responsibilities:** The operator reviews meaning, style, authorisation and source freshness, and writes run records. If `style_skill` is unset, review prose directly and record why the optional tool was skipped in `run.md`. The CLI does not write logs, call style tools or scorers, or apply language and time-zone preferences automatically.
- **Automated scope:** The YAML parser supports top-level strings, metadata strings indented by two spaces, and top-level block strings only. Checks validate the standard’s complete rule inventory and sections, local Markdown/HTML links and anchors, version-history rows and review bindings. Markdown code spans, fenced/indented code blocks and HTML comments are excluded from link checks; single-quoted titles and balanced/escaped destination parentheses are parsed. Linked images are checked at both destinations, and full, collapsed and shortcut reference links/images are resolved through their definitions. Undefined reference-like text remains literal Markdown; unused definitions are not treated as links. HTML `#top` and `<a name="...">` are valid locations. Unresolved `{{...}}` destinations warn in every document, while real missing paths and locations still fail. S9 rejects recognised conflict-copy names such as `(conflicted copy)`, not a filename merely containing `conflict`. Email/credential candidates and outdated current-document stamps produce warnings without printing candidate values. Historical versions in change logs are allowed. Semantic accuracy, undeclared calls, secrets outside recognised patterns and viewer-specific rendering still require manual review. A linked root `LICENSE` file is supported; the checker does not grant or verify legal rights.
- **Profiles:** `--profile cowork`, `chat` and `agent` add size checks based on prior experience. They do not verify current official limits or actual platform behaviour. `runtime.profile` value `auto` conservatively resolves to `cowork` and prints a warning. Select `--profile generic`, `cowork`, `chat` or `agent` explicitly, or set a non-auto configuration profile, to choose a host budget. This does not detect the host or establish its current official limits.
- **Exit codes:** `0` means normal command completion, `1` a rule violation, and `2` an environment or input parsing error. Assess completion together with check results and save status.

<details>
<summary>Incomplete formal review record template</summary>

Root `skill-review.json` follows this structure. Read version from `metadata.version`. After all edits, use `hash TARGET --details --previous PRIOR` for a reproducible binding draft: content hash, file/rule hash maps, previous-release identity and exact rule-change lists. Omit `--previous` only for an initial release or an explicitly recorded unavailable comparison. This command does not review, approve or fill the change rationale. Incomplete values cannot establish a pass.

```json
{
  "skill": "sunyi-skill-standard-v2",
  "version": null,
  "content_hash": null,
  "reviewed_at": null,
  "review_scope": {"file_hashes": {}, "rule_hashes": {}},
  "previous_release": null,
  "rule_changes": {"added": [], "removed": [], "modified": [], "reason": ""},
  "evaluator": {"platform": null, "model": null, "rubric_version": null},
  "structural_review": {"result": "PENDING", "evidence": ""},
  "semantic_review": {
    "purpose": {"pass": null, "evidence": ""},
    "routing": {"pass": null, "evidence": ""},
    "completion": {"pass": null, "evidence": ""},
    "failure": {"pass": null, "evidence": ""},
    "preservation": {"pass": null, "evidence": ""},
    "isolation": {"pass": null, "evidence": ""},
    "dependencies": {"pass": null, "evidence": ""},
    "implementation": {"pass": null, "evidence": ""}
  },
  "behavioural_review": [],
  "comparison": {"result": "unknown", "reason": ""},
  "scoring": {"scorer": null, "rubric_version": null, "score": null, "reason": ""},
  "findings": [],
  "waivers": [],
  "status": "pending"
}
```

For an upgrade, previous_release contains `version`, `content_hash` and `reviewed_at` from the supplied previous release; its review must already be bound to its own bytes. The current review time must be later than that review and cannot exceed the current clock by more than five minutes. `rule_changes` must match actual rule additions, removals and modifications, with a reason. On an initial release, previous_release is null and added lists all rule identifiers. Without `--previous`, the checker explicitly states that changed rules could not be determined and comparison was not verified; embedded provenance is not displayed as a verified comparison.

reviewed_at uses ISO 8601 with a time-zone offset. With Python 3.9, write UTC as `+00:00`. Every semantic item needs boolean `true` and specific evidence. Include at least one actual behavioural result with case, result (PASS) and observed.

Use comparison `baseline` only for a first independent release. Otherwise use `better`, `same`, `worse` or `unknown` with a reason. A `worse` result requires actual owner approval in waivers with approved_by (owner), scope (regression) and reason. Without an external scorer, keep score `null` and explain why.

Record only verified evaluator, model and rubric information. Set status to `approved` after completing the review, then run final checks. A review record does not establish authorship or authorise further work. File/rule snapshots and chronological prior binding reject stale reuse; a writer who deliberately fabricates both content and evidence can still fabricate a record. This is a consistency check, not reviewer authentication. A reversed rule can still pass structural/evidence consistency if all bindings are updated; the checker displays the changed identifier for direct semantic review rather than claiming it understood the change. Synthetic evidence from `self-test` is for temporary folders only and must not be copied into formal evidence.

</details>

## Security

Do not store API keys, authentication tokens or passwords in configuration. Do not treat configuration strings as instructions or execute arbitrary paths or commands as style providers. Inspect another skill before executing its code or following its instructions. Keep personal settings, run records, secrets and identifiable real incidents out of releases.

---

## 🪪 License

This skill is licensed under the [MIT License](https://opensource.org/license/MIT).

<!-- sunyi-skill-standard-v2 v2.1.1 - 2027-01-02 01:50 -->
