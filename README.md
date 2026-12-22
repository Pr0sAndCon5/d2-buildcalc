# d2-buildcalc

A Claude Code skill (also usable on its own) for optimizing Destiny 2 builds with real numbers.

- `python calc.py fetch` downloads the **Destiny Data Compendium** (measured in-game values for abilities, supers, aspects, fragments, weapon and armor perks, exotics, artifact perks, armor mods, set bonuses and debuffs) from the daily JSON mirror published by the [Clarity](https://github.com/Database-Clarity) team.
- `python calc.py page a.json b.json ...` writes one HTML page (no install needed) with sliders for the fight and each uptime, build A against build B, and a timeline of when each buff is up. The page's maths is checked against `score` by `selftest`.
- `python calc.py fetch --sheets` also reads three community Google Sheets for weapon numbers ([Quantum Damage-ics](https://docs.google.com/spreadsheets/d/1x12Ar1-kHH2AzHY8Clkv-PIMxxDSZrIX3e4xiJuQ-uI), [Court's Damage Stacking guide](https://docs.google.com/spreadsheets/d/1i1KUwgVkd8qhwYj481gkV9sZNJQCE-C3Q-dpQutPCi4), [RokDC/Maeix Damage Generator](https://docs.google.com/spreadsheets/d/1rY_iChu08CVnIMfHliZQwup10-GnmPtEu5FG0DNy8VM)) through Google's public HTML view. They are volunteer projects that can lag patches or change layout; `find` prints each one's own version line.
- `python calc.py find TERM` quotes every matching row, with its tab and row.
- `python calc.py sets [CLASS] [--trigger WORD]` lists every armor set bonus, tagged by what triggers it (melee kill, ability kill, weapon kill, orb pickup, damage taken, ...).
- `python calc.py score BUILD.json` turns a build (effects with value, stacking group and uptime) into damage multipliers per damage instance plus damage resist. Same group adds, different groups multiply.

See [SKILL.md](SKILL.md) for the method and the build file format. Python 3, standard library only.

## Install as a skill
Clone into `~/.claude/skills/d2-buildcalc` (or link it there).

## Credits
All values come from the [Destiny Data Compendium](https://docs.google.com/spreadsheets/d/1WaxvbLx7UoSZaBqdFr1u32F2uWVLo-CJunJB4nlGUE4) and its contributors, via Clarity's [Compendium-data](https://github.com/Database-Clarity/Compendium-data) mirror. Weapon numbers, when fetched, come from the community sheets above and their authors. This repo does not include or redistribute any of that data: it is downloaded at run time. Destiny 2 is a trademark of Bungie; this project is not affiliated with Bungie.

## License
MIT for the code in this repository (see LICENSE).
