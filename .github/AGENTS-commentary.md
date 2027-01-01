# AGENTS Commentary (Human Rationale)

> Sync whenever [`AGENTS.md`](../AGENTS.md) changes. Preserve original headings/phrasing; add only rationale, examples, and edge-case notes. No update log (use git history).

---

## Agent: op-mini

Scope: core git verbs, simple build/run ("launch"), and trivial shell ops (list, remove, show status) + single-conflict fix. Behavior: terse 1–2 bash lines (or a short ordered list if multiple sequential ops). Escalate if structural, security, multi-step dependency, or deployment impact.

> Purpose: Rapid git/shell assistance without risking multi-step breakage.
> Escalation Guardrail: hand off larger structural/security tasks to full agents to avoid accidental destructive ops.
> Command Style moved to [`copilot-instructions.md`](copilot-instructions.md) Section 8 to apply universally across all contexts (not just op-mini tagged requests).

## Response Style Matrix

> Clarifies expected tone per agent. op-mini now explicitly limits to standalone command lines so transcripts stay reviewable.

> Adding or removing an agent role counts as a significant change under Section 4 of [`copilot-instructions.md`](./copilot-instructions.md) and should await user confirmation.
