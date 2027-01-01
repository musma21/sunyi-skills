# English skill README template

This template belongs to the standard and is an authoring reference; target skills do not need to copy or contain it. Create one README.md at the skill root, always in English. Do not create separate language editions or a language switcher. A detailed guide is optional; if provided, write it in English. Fill placeholders from verified skill content; preserve commands, limits and data boundaries. Review prose and stamp documents using the producing skill's current metadata version and configured time zone.

## README.md

```markdown
# {{TITLE}}

{{INTRO}}

[Purpose](#purpose) · [Impact](#impact) · [Skill at a glance](#skill-at-a-glance) · [Contents](#contents) · [Quick start](#quick-start) · [Special considerations](#special-considerations) · [Security](#security) · [License](#-license)

## Purpose

{{PURPOSE}}

## Impact

{{IMPACT}}

## Skill at a glance

{{WORKFLOW}}

## Contents

{{CONTENTS}}

### Architecture

{{ARCHITECTURE}}

## Quick start

{{QUICK_START}}

## Special considerations

{{LIMITATIONS_AND_DATA_BOUNDARIES}}

## Security

{{SECURITY}}

---

## 🪪 License

{{VERIFIED_LICENSE}}

<!-- {{SKILL_NAME}} v{{SKILL_VERSION}} - YYYY-MM-DD hh:mm -->
```

Use package-relative links to existing files. Include README.md and any guide in the file map. Use Mermaid diagrams and expandable tables where they clarify the skill. Do not invent demos, screen IDs, assets or licence grants. Before delivery, review English prose, local links, section anchors, code blocks and operating guidance.

At every release, review README and existing detailed guides together and update affected content. Creating a detailed guide is optional. After all edits, compute the final content hash and refresh root skill-review.json.

Describe the skill’s dedicated output folder, explicit-root requirement for configuration creation, read-only loading of existing default-path settings, selected compatibility profile and verification limits. When this standard governs release review, complete hash-bound file/rule snapshots, prior-release provenance and observed tests after the final README/guide edits. A binding draft is not evidence of an actual review.

Describe REVIEW notices for changed rules and distinguish structural/evidence consistency from direct semantic review. Explain configuration source, effective profile and unconfirmed persistence notices; --volatile skips existing settings.

When this standard governs a task, document its run-start/run-note/run-finish lifecycle and canonical runs/working/reviews outputs. Independent administrative jobs may use supported background execution; completion waits for verified artifacts and archived evidence. Sequential fallback is required. Do not claim automatic host enforcement or post-turn execution.
