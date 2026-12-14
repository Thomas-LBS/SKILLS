# SKILLS

A curated library of Claude skills by Thomas Lebas, Product Designer. Each skill packages a tested method into ready-to-import instructions for Claude.

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/thomaslbs)&nbsp;&nbsp;&nbsp;[![Portfolio](https://img.shields.io/badge/Portfolio-E53935?logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0id2hpdGUiPjxwYXRoIGQ9Ik05IDNhMiAyIDAgMCAwLTIgMnYxSDRhMiAyIDAgMCAwLTIgMnY0aDIwVjhhMiAyIDAgMCAwLTItMmgtM1Y1YTIgMiAwIDAgMC0yLTJIOXptMCAyaDZ2MUg5VjV6TTIgMTN2NmEyIDIgMCAwIDAgMiAyaDE2YTIgMiAwIDAgMCAyLTJ2LTZoLTh2MWExIDEgMCAwIDEtMSAxaC0yYTEgMSAwIDAgMS0xLTF2LTFIMnoiLz48L3N2Zz4%3D)](https://thomaslebasdesign.com/)&nbsp;&nbsp;&nbsp;[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/thomas-lebas26/)

⭐ If you find these skills useful, please star the repo!

## Skills

| Skill | What it does | Download |
|---|---|---|
| [personal-branding-coach](personal-branding-coach/SKILL.md) | Coaches you step by step to build an authentic, distinctive personal brand: goals, proof, values, audiences, Ikigai, positioning with a Golden Circle, story, visual identity, a matching kit for LinkedIn, CV, portfolio, Medium and email, and a 90-day plan to test and improve your brand if you want. Includes independent AI audit prompts at each major step. | [ZIP](personal-branding-coach/personal-branding-coach.zip) |
| [index-architecture-organizer](index-architecture-organizer/SKILL.md) | Organizes any project (GitHub repo, docs, knowledge base, Obsidian vault, prompt library) as a tree of nested indexes, so people and AIs find what they need from one root index without reading everything. Three modes: create the structure of a new project, restructure an existing one, or audit and fix it. Every change is proposed first and applied only after your approval. Includes scripts to check the structure, create a project, generate missing indexes and move files without breaking links. | [ZIP](index-architecture-organizer/index-architecture-organizer.zip) |

## How to install a skill

1. Download the skill's ZIP file.
2. In Claude, go to **Customize > Skills**.
3. Add a skill, choose the upload option and select the ZIP.
4. Turn the skill on, then just ask Claude, for example: *"Help me build my personal brand."*

Not using Claude? Extract the `SKILL.md` file from the ZIP and add it to a chat in any AI tool.

Some skills include scripts (index-architecture-organizer, for example). They need Python 3.8 or later, with nothing else to install. Without Python, the skill still works, but without the automatic checks.

## License

All skills are licensed under [CC BY-NC 4.0](LICENSE.md).

- **Personal use is free**, with credit to Thomas Lebas.
- **Commercial use requires a paid license** (reselling, paid courses or coaching, use inside a company). Contact me on [LinkedIn](https://www.linkedin.com/in/thomas-lebas26/).

## Conventions for adding a skill

1. **Folder**: one folder per skill, named like the skill (lowercase letters, digits and hyphens), e.g. `index-architecture-organizer/`.
2. **Contents**: `SKILL.md` with its name, description and a header line "Created by Thomas Lebas · version X.Y · date"; any `references/`, `scripts/` or `assets/` it links to; and `<skill-name>.zip`, the package to import into Claude.
3. **Version**: the version lives in the `SKILL.md` header and the ZIP is rebuilt at each release; file and folder names never change.
4. **README**: one row in the Skills table, with a link to `SKILL.md`, a description that says what the skill does and for whom, and a link to the ZIP.
5. **License**: every skill is published under CC BY-NC 4.0 and credits Thomas Lebas.
6. **Check**: `python3 index-architecture-organizer/scripts/check_index.py` reports 0 errors before merging.

## Enjoying these skills? Here's how you can help

- ⭐ **Star this repo.** It takes one click, helps other people find these skills, and tells me which ones are worth building next.
- ☕ **[Buy me a coffee](https://buymeacoffee.com/thomaslbs).** If a skill saved you time or helped you land an interview, a coffee keeps the next one coming.
- 💬 **Share your feedback.** Tell me what worked, what didn't and which skill you'd like to see. [Open an issue](https://github.com/Thomas-LBS/SKILLS/issues) or message me on [LinkedIn](https://www.linkedin.com/in/thomas-lebas26/).

Thank you! 🙏
