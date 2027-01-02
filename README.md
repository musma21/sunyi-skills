# sunyi-skills

The public repository for Andrew's personal agent skills. Each skill is a folder in the repository root. Built from the `sunyi-repo` skeleton 1.0.0. Version 1.0.2.

[Purpose](#purpose) · [Impact](#impact) · [Repository at a glance](#repository-at-a-glance) · [Contents](#contents) · [Quick start](#quick-start) · [Special considerations](#special-considerations) · [Security](#security) · [Version log](#version-log) · [License](#-license)

## Purpose

- Keep the history of every skill change.
- Use the folder that agents read, `/Users/sunyi/.agents/skills`, as the local clone, so there is no second copy to synchronise.

## Impact

| Without the repository | With it |
|---|---|
| An overwritten skill is hard to recover. | Any committed version can be restored. |
| Changes between versions are compared by hand. | `git diff` shows them. |

## Repository at a glance

```mermaid
flowchart LR
    A["Edit a skill in<br/>~/.agents/skills"] --> B["Review with git diff"]
    B --> C["Commit"]
    C --> D["Push to sunyi-skills"]
```

## Contents

| Item | Path | Description |
|---|---|---|
| README | [README.md](README.md) | Purpose, layout and setup. |
| Ignore rules | [.gitignore](.gitignore) | From `sunyi-repo`, plus `skills-metadata.json` and `disabled-skills.json`. |
| Copilot instructions | [copilot-instructions.md](.github/copilot-instructions.md) | Common rules plus rules for this repository. |
| Instruction commentary | [compilot-instructions-commentary.md](.github/compilot-instructions-commentary.md) | The same rules with reasons. |
| Agent commentary | [AGENTS-commentary.md](.github/AGENTS-commentary.md) | Reasons for the rules in a future `AGENTS.md`. |
| Skills | `<skill-name>/` | Added from the local folder. |

### Architecture

```text
/Users/sunyi/.agents/skills/     local clone
├── .git/
├── .github/
├── .gitignore
├── README.md
└── <skill-name>/
    ├── SKILL.md
    ├── README.md
    ├── references/
    └── scripts/
```

## Quick start

Connect an existing skills folder once. The last command stops without changing anything if a local file has the same name as a file in this repository.

```sh
cd /Users/sunyi/.agents/skills
git init -b setup
git remote add origin https://github.com/musma21/sunyi-skills.git
git fetch origin
git switch -c main --track origin/main
```

Then record a change to one skill:

```sh
git add <skill-name>
git diff --cached
git commit -m "<skill-name>: <change>"
git push
```

## Special considerations

- **Left out of the skeleton copy:** its example skills, prompts, path instructions, templates, workflows and numbered samples belong to other projects. Example skills inside this folder could also be loaded as real ones.
- **Work records:** skill output and settings belong outside this folder, so they are not committed.
- **Ignored names:** `.gitignore` excludes names such as `lib/`, `output/` and `*.zip`. Run `git status --ignored` after adding a skill.
- **Switching branches:** checking out another branch changes the skills that agents read.

## Security

This repository is public: anyone can read every pushed file and its history. Before each push, check `git diff --cached` for credentials, customer and colleague names, email addresses, and internal links or paths. Deleting a file later does not remove it from history.

## Version log

| Version | Date | Change |
|---|---|---|
| 1.0.2 | 2027-01-02 | Ignored `skills-metadata.json` and `disabled-skills.json`. |
| 1.0.1 | 2027-01-02 | Updated the introduction and security guidance for public visibility. |
| 1.0.0 | 2027-01-02 | Repository created from `sunyi-repo` 1.0.0. |

---

## 🪪 License

No license has been chosen.

<!-- sunyi-skills v1.0.2 - 2027-01-02 14:39 -->
