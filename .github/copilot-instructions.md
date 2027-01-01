<!--
	Copilot Repository Instructions – sunyi-skills
	Version: 1.0.0 (2027-01-02)
	Purpose: Guardrails for AI assistance in the personal skills repository.
	Priority Order: Security > Integrity > Clarity > Performance > Convenience.
-->

# Copilot Instructions (Template First, Repo-Specific Later)

> Commentary rationale: see [`.github/compilot-instructions-commentary.md`](compilot-instructions-commentary.md) for condensed reasoning and repo-specific examples.

## 1. Security & Safety
No secrets; never suggest inline credentials. Escape injected text; retain XSS guards. Heavy frameworks (React/Vue/etc.) only by explicit request. Ask before changing version format, hook behavior, tracked modules, encryption approach, or refactoring >3 files.

## 2. Performance Guidelines
Clarity first. Defer caching until measured bottleneck (e.g. repeated session navigation slowdown). Avoid speculative service worker additions without approval.

## 3. Changes Requiring Confirmation
Public API rename/remove; hook logic edits or new hooks; tracking module list changes; significant folder moves; new external dependency or package additions.

## 4. Response Protocol
Significant = (>3 files) OR version format change OR loader order change OR new dependency OR hook semantics change. For significant: plan + impact + wait for user yes. For small: patch + concise diff summary. Always report Build/Lint/Test PASS/FAIL or provide manual checklist if tests absent.

## 5. Localization & Content
Default language for persistent artifacts (README, instructions, code comments, commit messages, GitHub Issues, Pull Requests, Actions, Agent Tasks) is English unless explicitly requested otherwise. Korean responses only on user request; do not persist Korean code comments unless instructed.

## 6. Documentation Protocol
Major change → update: root `README.md`, affected module top comments, changed/new functions as well. Keep commentary file in sync with this file. Prompt: "Update documentation artifacts now? (yes/no)". When referencing another Markdown file in this repository, always include a Markdown link to its relative path (must not omit the link).

## 7. Maintenance & Review on various instructions

**Scope:** This section applies to all instruction files in this repository:

- `.github/copilot-instructions.md` (this file)
- `.github/*-instructions.md` (any additional instruction variants)
- `AGENTS.md` (agent configuration and command style)

DO:

- **MANDATORY: Update corresponding commentary file IMMEDIATELY after ANY change to instruction files. No exceptions.**
  - `.github/copilot-instructions.md` → `.github/compilot-instructions-commentary.md`
  - `AGENTS.md` → `.github/AGENTS-commentary.md`
- Compress wording when editing.
- Provide delta summary for broad edits.
- Ask: "Apply condensed update? (yes/no)" before large condensation.
- Keep files skimmable (copilot-instructions <~150 lines, AGENTS <~70 lines) while preserving guardrails.
- Structure commentary so each section repeats instruction text verbatim followed by blockquoted human notes.

DON'T:

- Paraphrase instruction text inside commentary (must stay verbatim).
- Add new inline comments in instruction files (explanations live only in commentary).
- Skip commentary sync after changing any section of any instruction file.

## 8. Command Style and Conversation Tones

**Shell/Git/GitHub Operations (all contexts):**

- One command per line; do not chain with `&&`, `;`, or pipes purely for batching.
- For multi-step tasks, list commands separately (numbered or bullet) and execute sequentially.
- Provide brief context when multiple commands are required instead of compaction.

**Do / Avoid Quick Reference:**

Do: focused patches, clear commits, keep naming/version rules. Avoid: eval reintroduction, manual timestamp hacking, suffix repurposing, large refactors without confirmation.

> Agent role rationale: see [`.github/AGENTS-commentary.md`](AGENTS-commentary.md).

---

## 9. Repository Context (Repo-Specific)

- Purpose: source-controlled home of Andrew's personal skills
- Main folders: each `<skill-name>/` folder in the root holds one skill
- Entry point: `<skill-name>/SKILL.md`
- Local clone: `/Users/sunyi/.agents/skills`, which agents read directly

## 11. Versioning Model (Repo-Specific)

- Format: `x.y.z`, starting at `1.0.0`
- Each skill's version is recorded in `metadata.version` in its `SKILL.md`
- This repository's version is recorded in [`README.md`](../README.md)
- Hooks that change it: none

## 14. Documentation Protocol (Repo-Specific Detail)

- Update documents when these change: a skill's purpose, usage, files or version
- Ask before editing: any skill other than the one requested

## 15. README Separation (Repo-Specific)

- Root [`README.md`](../README.md): repository purpose, layout and setup
- Each skill's `README.md`: that skill only

---
## 16. Andrew's Personal Preference

### Daily Work Session Management

**`/init-today`** - Start daily work session:
1. Review last session from [`journal.md`](../journal.md): content + remaining TO-DO
2. Ask user:
   - Today's must-finish goal (desired state, not implementation details)
   - Target completion time
   - Rough task breakdown
3. Generate detailed task list → present for user confirmation
4. Create new [`journal.md`](../journal.md) section with today's date + user inputs (commit only, no push)
5. Navigate open terminal to workspace root directory
6. Just update [`journal.md`](../journal.md) only. DO NOT PROCEED WITH TASKS. STOP AFTER UPDATE journal.md.

**`/check-today`** - Progress check with active intervention:
1. Execute `date "+%Y-%m-%d %H:%M:%S"` in terminal to get current timestamp
2. Read target completion time from journal.md (use extended time if previously adjusted)
3. Calculate time remaining vs incomplete tasks
4. Report: current time, target time, time remaining, incomplete tasks count
5. Assess bottleneck indicators:
   - Single task consuming >3 hours without progress
   - Tasks unrelated to stated goal (from "## 목표")
   - Perfectionist polish vs essential functionality
6. If bottlenecked: propose moving time-consuming non-essential tasks to `## Backlog` subsection
   - Wait for user agreement
   - If agreed: update journal.md (add `## Backlog`, move tasks from TO-DO), commit only
7. If user insists on continuing: propose extended deadline
   - Update "## 마감 시간" field directly
   - Add `## 마감 시간 변경 이력` subsection with timestamp + reason
   - Commit journal.md (no push)
8. Next `/check-today` must use the extended deadline for calculations

**`/break-today`** - Start break (meal, meeting, etc.):
1. Execute `date "+%Y-%m-%d %H:%M:%S"` to get break start time
2. Ask user: reason for break, expected return time
3. Add `## 휴식 기록` subsection to journal.md if not exists
4. Record: `- HH:MM-??: [reason]` (end time TBD until /resume-today)
5. Commit journal.md (no push)

**`/resume-today`** - Return from break:
1. Execute `date "+%Y-%m-%d %H:%M:%S"` to get resume time
2. Update last break entry in `## 휴식 기록`: replace `??` with actual return time
3. Commit journal.md (no push)
4. Note: deadline remains unchanged (break time does NOT extend deadline)

**`/drop-today`** - Emergency interruption:
1. Show: completed work, drop timestamp, elapsed time, backlog items
2. Wait for user confirmation
3. Update [`journal.md`](../journal.md) with interruption record

**Auto-check (when past target time):**
- Detect user still working after target completion time
- Ask: extend target time or invoke `/drop-today`?

**`/close-today`** - Successful completion:
1. Show: completed work, completion timestamp, total elapsed time, lessons learned (if any)
2. Ask: remaining TO-DO items for next session?
3. Update [`journal.md`](../journal.md) with completion record
4. Run: `cmtpsh` (commit + push changes)

---
If any section conflicts with user’s direct request, explicitly raise the conflict before proceeding.

<!-- END -->
