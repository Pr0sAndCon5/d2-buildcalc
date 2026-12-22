---
name: d2-buildcalc
description: Destiny 2 build optimizer for any class, subclass or activity. Looks up real numbers (damage, buff %, durations, cooldowns, triggers) from the Destiny Data Compendium, compares every armor set bonus by what triggers it, and scores builds as damage multipliers per damage instance with uptime and damage resist. Use whenever someone wants to compare Destiny 2 build options, asks which armor set, exotic, fragment, artifact perk or mod is better, how buffs stack, how much damage something adds, or wants to optimize or "theorycraft" a build, even if they don't say "calculator".
---

# Destiny 2 build calculator

`calc.py` (Python 3, stdlib only) in this folder. Data is the **Destiny Data Compendium** (community spreadsheet of measured in-game values), mirrored daily as JSON by the Clarity team. Bungie's own item text (no numbers) is in the Destiny 2 manifest, e.g. via light.gg or any Bungie API tool.

## Commands
- `calc.py fetch [--sheets]`: download the Compendium. Run it first, and again when the data is older than a week or a patch landed (`find` prints the data date). `--sheets` also downloads the community sheets below.
- `calc.py find TERM [-A N] [--tab NAME]`: every Compendium row containing TERM, plus N continuation rows (default 1). Tabs: Weapon Perks, Armor Perks, Artifact Perks, Armor Mods, Arc, Solar, Void, Stasis, Strand, Prismatic, Exotic Class, Class Abilities, Exotic Weapons, Exotic Armors, Game Mechanics.
- `calc.py sets [CLASS] [--trigger WORD]`: every armor set's 2- and 4-piece bonus with trigger tags (melee kill, powered melee, ability kill/damage, weapon kill, orb pickup, damage taken, super, finisher, explosive, ammo/reload, in combat), and, optionally, the pieces the player owns for CLASS (Titan, Hunter or Warlock; see *Owned gear* below, else skipped).
- `calc.py score BUILD.json`: damage multiplier per damage instance (average at the stated uptimes and peak at full uptime) and total damage resist.
- `calc.py page BUILD.json... [-o FILE] [--title T]`: one standalone HTML page (no install, opens in any browser, can be hosted or shared) for players who want to see it, not read it. Fight sliders (kills per 10 s, enemies per pack, grenade interval, kills per orb, adds/majors/boss), uptime sliders for effects without a trigger, build A against build B with the difference, the fight played out as a timeline, and every effect's source. Default output `~/.destiny2/calc/page.html`. Offer it whenever you compare two or more builds.
- `calc.py selftest` (with Node installed, it also checks that the page's engine gives the same numbers as `score`).

## Community sheets (weapon numbers; read the caveats)
The Compendium has no base weapon damage per frame. `fetch --sheets` reads three public Google Sheets through Google's HTML view, the same way Clarity reads the Compendium, and `find` then searches them too (tab names prefixed `quantum:`, `stacking:`, `generator:`):
- **Quantum Damage-ics**: raw weapon DPS per frame and exotic against boss targets (burst, sustained, total damage). Its own assumptions (Backup Mag, reload buffs, no weaken unless noted) are on its Home tab: quote them with any number.
- **Court's Damage Stacking guide**: buff and debuff categories, which ones stack, values and durations, PvE and PvP.
- **RokDC/Maeix Damage Generator**: special and heavy weapon database. Its own page said in December 2026 that every weapon still needed retesting after The Edge of Fate: treat its numbers as pre-Edge of Fate.

Caveats, every time you use them:
- They are volunteer projects, not Bungie data and not ours. They lag patches. `find` prints each sheet's own version line ("Game version: … 9.7.0.1", "Last Data Change: …"): compare it with the current patch and say how old the number is.
- Owners can rename tabs, move columns or make a sheet private at any time. `fetch` keeps the old copy when one fails and says so; a tab that comes back empty usually means the layout changed.
- Cells are flattened to `a | b | c` rows: read the header row (often a few rows above the hit, use `-A` or a broader term) before quoting a column.
- Credit the sheet by name when quoting it.

## How to optimize a build
1. **Pin down the kill pattern first.** What deals the damage (weapons, an ability, a super) decides which triggers ever fire. A set bonus that triggers on weapon kills does little in a build that kills with abilities. Tag every option with `sets --trigger` and drop the ones whose trigger the build rarely hits.
2. **Get numbers, not adjectives.** For each candidate, `find` it and quote the Compendium value with its tab and row. Values in brackets are PvP (`160% [30%]` = 160% PvE, 30% PvP). `?` means nobody has measured it: say so and don't invent one.
3. **Know the stacking rules.** Since The Edge of Fate (July 2025), melee damage buffs add together instead of multiplying, and melee damage no longer scales Scorch or Ignition (Bungie, This Week in Destiny 2025-06-19). Buffs in different groups multiply: an enemy debuff (weaken), a weapon surge and a melee buff multiply each other. The Compendium often states the group in the entry ("Multiplicative melee damage increase"); follow that over these defaults. When the group is unknown, run both cases and show the difference.
4. **Estimate uptime honestly.** Uptime = min(1, duration × how often it triggers). Write the reasoning next to each number ("Knockout 6 s, refreshed by any kill below 30% HP; ~0.8 in add clear, ~0.3 on a boss"). Score add clear, majors and bosses separately: the same build has very different uptimes in each.
5. **Weigh feasibility.** Note what the player owns (`sets` shows pieces and archetypes when *Owned gear* is set up) and how hard the rest is to get (raid, dungeon, featured rotation, vendor). A small gain that needs a raid set is worth saying, but rank it after what they can use today.
6. **Score and compare.** Write one BUILD.json per variant and run `score` on each; present a table of the variants side by side, then a short recommendation with its assumptions.

## BUILD.json
Store a player's build files in `~/.destiny2/calc/builds/` (data, never committed).
```json
{
  "instances": {
    "consecration_slam": {"base": 472.5, "tags": ["melee", "solar"]},
    "ignition": {"base": null, "tags": ["ignition", "solar"]}
  },
  "effects": [
    {"name": "Knockout", "bucket": "melee", "value": 1.6, "uptime": 0.8, "applies": ["melee"],
     "src": "Compendium Prismatic r72", "why": "melee kills keep it up in add clear"},
    {"name": "Weaken", "bucket": "debuff", "value": 0.15, "uptime": 0.5, "applies": ["melee", "ignition"], "src": "..."},
    {"name": "Facet of Protection", "bucket": "dr", "value": 0.2, "uptime": 0.6, "src": "..."}
  ]
}
```
- `trigger` (optional, used by `page`): when the effect is on during the simulated fight, instead of a fixed `uptime`. `{"on": "kill", "for": 6}` (seconds after each kill; also `grenade`, `orb`), `{"on": "near", "min": 3}` (that many enemies in the pack), `{"on": "combat", "after": 24}`, `{"on": "while", "effect": "Frost Armor x5"}` (only while another effect is on: use it for every buff that depends on another), plus `"not_vs": ["boss"]` where it can't apply. Each hit is scored with the effects on at that moment, so buffs that come up together count together. `score` ignores triggers and uses `uptime`.
- `name` (optional): the build's label on the page. Instances may set `rate` (hits per kill, default 1) for damage that doesn't happen on every hit, e.g. an Elite-kill explosion at 0.1.
- `bucket`: effects in the same bucket add; buckets multiply. Use `dr` for damage resist (combined as 1 − ∏(1 − value × uptime); a simplification: say so when DR matters).
- `applies`: tags of the instances it boosts. `base` may be null when only the multiplier matters.
- Every effect needs `src`; `score` lists the ones missing it.

## Answering
Lead with the recommendation and the table, then the assumptions (uptimes, unknown groups, `?` values). Cite the Compendium (tab and row, with the data date) and Bungie's text where used, and mark anything from guides or videos as unverified. The output is a ranking under stated assumptions, not an exact DPS: say what in-game test would settle the closest call.

## Owned gear (optional)
`sets` reads `~/.destiny2/items.csv` (columns `name,type,class,itemHash,gear_tier,perks`; one row per item) and a Bungie API helper `d2.py` in a sibling folder named `destiny2` (it needs `creds()` and `manifest(c, table)`). Without them `sets` still lists every set, just without ownership. Ask the player what they own instead.
