# Using fbcheck inside AI assistants

Folder `fb-prepublish-checker/` is a standard skill: `SKILL.md` (name + description frontmatter, then instructions), `references/` (the dated knowledge base), `scripts/fbcheck/` (the Python tool). Plain-text versions for places without skills: `system-prompt.txt` (about 3,200 characters) and `system-prompt-short.txt` (about 960 characters).

Nobody tested these inside the real apps while building v1. "Docs say" means a vendor page was read. "Untested" means we did not verify.

| Platform | Format to use | What the vendor docs say | What is unverified |
|---|---|---|---|
| Claude | Skill folder (zip it with the folder at the root) | Skill = folder with `SKILL.md`; frontmatter `name` (lowercase, digits, hyphens, max 64) and `description` (docs: platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices, code.claude.com/docs/en/skills) | The exact upload steps in the claude.ai app; whether the script can run (needs code execution and Pillow/ffmpeg). Without code, the SKILL.md manual checklist still works. |
| ChatGPT | Upload the skill folder in Plugins > Skills > Add > Upload from your computer. Fallback: paste `system-prompt.txt` into a Project's instructions | Help page lists Create with chat, Create with editor, Upload from your computer (help.openai.com/en/articles/20001066-skills-in-chatgpt). The same page says the GPTs feature is being retired in favor of plugins (help.openai.com/en/articles/8554397-creating-and-editing-gpts) | Accepted upload format (zip or folder), whether scripts run, availability on free plans. Custom GPT instructions limit is reported as 8,000 characters by third parties; our prompt is about 3,200. |
| Gemini | Customise > Skills > Create > Create manually: paste the `description` and the body of `SKILL.md` as instructions; upload `references/*.json` as the skill's files. Fallback: `system-prompt.txt` | Gems are moving to skills from Nov 2026 for personal accounts; manual skill creation takes name, description, instructions and files (support.google.com/gemini/answer/18560919) | Whether Gemini imports a `SKILL.md` folder directly; no code execution assumed, so use manual mode. Availability by account and country. |
| Antigravity | Copy the `fb-prepublish-checker/` folder to `<project>/.agents/skills/` | Skills are folders with `SKILL.md`; `description` is required; workspace path `.agents/skills` (older `.agent/skills` still works); agent can run scripts (antigravity.google/docs/skills/) | Personal-scope path, and that Python, Pillow and ffmpeg are present on your machine. |

Tips
- Where the assistant can view images or frames, the skill asks it to check the visual policy areas itself (nudity, graphic violence, minors). That covers what the local script cannot.
- Where it cannot run code, it falls back to the manual checklist, and says the numbers (LUFS, sharpness) were not measured.
- Keep `references/` next to `SKILL.md`. Update the JSON files and the pin date when Meta changes a page.
