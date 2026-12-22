# d2-buildcalc

A Claude Code skill (also usable on its own) for optimizing Destiny 2 builds with real numbers.

- `python calc.py fetch` downloads the **Destiny Data Compendium** (measured in-game values for abilities, supers, aspects, fragments, weapon and armor perks, exotics, artifact perks, armor mods, set bonuses and debuffs) from the daily JSON mirror published by the [Clarity](https://github.com/Database-Clarity) team.
- `python calc.py find TERM` quotes every matching row, with its tab and row.
- `python calc.py sets [CLASS] [--trigger WORD]` lists every armor set bonus, tagged by what triggers it (melee kill, ability kill, weapon kill, orb pickup, damage taken, ...).
- `python calc.py score BUILD.json` turns a build (effects with value, stacking group and uptime) into damage multipliers per damage instance plus damage resist. Same group adds, different groups multiply.

See [SKILL.md](SKILL.md) for the method and the build file format. Python 3, standard library only.

## Install as a skill
Clone into `~/.claude/skills/d2-buildcalc` (or link it there).

## Credits
All values come from the [Destiny Data Compendium](https://docs.google.com/spreadsheets/d/1WaxvbLx7UoSZaBqdFr1u32F2uWVLo-CJunJB4nlGUE4) and its contributors, via Clarity's [Compendium-data](https://github.com/Database-Clarity/Compendium-data) mirror. This repo does not include or redistribute that data: it is downloaded at run time. Destiny 2 is a trademark of Bungie; this project is not affiliated with Bungie.

## License
MIT for the code in this repository (see LICENSE).
