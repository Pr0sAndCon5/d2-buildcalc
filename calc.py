"""Destiny 2 build calculator. Stdlib only.

  calc.py fetch [--sheets]      download the Data Compendium (Clarity's daily JSON mirror); --sheets also the community sheets
  calc.py find TERM [-A N] [--tab NAME]   search every Compendium tab and fetched sheet (N continuation rows, default 1)
  calc.py sets [CLASS] [--trigger WORD]   every armor set: 2/4-piece text, triggers, pieces owned (CLASS default Titan)
  calc.py score BUILD.json      damage multipliers per damage instance and damage resist, at stated uptimes
  calc.py page BUILD.json... [-o FILE] [--title T]   one standalone HTML page: fight simulation, sliders, A against B
  calc.py selftest

Data lives in ~/.destiny2/calc (never commit it). Owned pieces (optional) come from ~/.destiny2/items.csv; see SKILL.md.
"""
import collections, csv, html, json, os, re, sys, time, urllib.request

ARCHETYPES = {"Brawler", "Bulwark", "Colossus", "Demolitionist", "Grenadier", "Gunner", "Paragon", "Powerhouse",
              "Reaver", "Siegebreaker", "Skirmisher", "Specialist"}
HOME = os.path.join(os.path.expanduser("~"), ".destiny2")
DIR = os.path.join(HOME, "calc")
URL = "https://raw.githubusercontent.com/Database-Clarity/Compendium-data/HEAD/compendium.json"
# Community Google Sheets read through Google's public HTML view (the way Clarity reads the Compendium).
# Not maintained by us or by Bungie: each prints its own version line, and they lag patches. Weapon numbers live here.
SHEETS = {
    "quantum": ("1x12Ar1-kHH2AzHY8Clkv-PIMxxDSZrIX3e4xiJuQ-uI", "Quantum Damage-ics (raw weapon DPS by frame, boss targets)"),
    "stacking": ("1i1KUwgVkd8qhwYj481gkV9sZNJQCE-C3Q-dpQutPCi4", "Court's Damage Stacking guide (buff categories and stacking)"),
    "generator": ("1rY_iChu08CVnIMfHliZQwup10-GnmPtEu5FG0DNy8VM", "RokDC/Maeix Damage Generator (special and heavy weapons)"),
}
STAMP = re.compile(r"game version|^version:|last data change|up-to-date as of|retest", re.I)

# Trigger words for armor sets, checked against the Compendium text (first match per word list wins nothing: all listed).
TRIGGERS = {
    "melee kill": r"melee kill|melee final blow", "powered melee": r"powered melee",
    "ability kill/damage": r"ability (?:damage|kill)|grenade kill|solar ability|arc ability|void ability",
    "weapon kill": r"weapon kills?|final blows with \w+ weapons|precision", "orb pickup": r"orb of power",
    "damage taken": r"receiving|being hit|shields? (?:are )?broken|upon healing shield|damage taken",
    "super": r"super", "finisher": r"finisher", "explosive": r"explosive|rocket|grenade launcher",
    "ammo/reload": r"ammo|reload", "in combat": r"in combat",
}


def tab_rows(tab):
    rows = collections.defaultdict(dict)
    for g in tab["grid"]:
        p = g["cell"].get("plain", "").strip()
        if p and p != "-":
            rows[g["row"]][g["col"]] = p.replace("\n", " / ")
    return [(r, " | ".join(rows[r][c] for c in sorted(rows[r]))) for r in sorted(rows)]


def load():
    f = os.path.join(DIR, "compendium.json")
    if not os.path.exists(f):
        sys.exit("No data: run calc.py fetch")
    with open(f, encoding="utf-8") as h:
        d = json.load(h)
    return d["fetchedAt"], {t["name"]: tab_rows(t) for t in d["tabs"] if t["name"] != "Landing"}


def fetch():
    os.makedirs(DIR, exist_ok=True)
    with urllib.request.urlopen(URL, timeout=60) as r:
        data = r.read()
    json.loads(data)  # refuse to overwrite good data with a broken download
    with open(os.path.join(DIR, "compendium.json"), "wb") as h:
        h.write(data)
    at, tabs = load()
    print(f"Compendium fetched (data as of {at}): " + ", ".join(f"{k} {len(v)}" for k, v in tabs.items()))
    if "--sheets" in sys.argv:
        fetch_sheets()


def sheet_rows(page):
    out = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        cells = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        cells = [c for c in cells if c]
        if cells:
            out.append((len(out) + 1, " | ".join(cells)))
    return out


def fetch_sheets():
    get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8")
    os.makedirs(os.path.join(DIR, "sheets"), exist_ok=True)
    for key, (sid, label) in SHEETS.items():
        base = f"https://docs.google.com/spreadsheets/d/{sid}/htmlview"
        try:
            tabs = {n.replace("\\/", "/"): g for n, g in re.findall(r'\{name: "([^"]*)", pageUrl: "[^"]*gid=(\d+)', get(base))}
            data = {n: sheet_rows(get(f"{base}/sheet?headers=true&gid={g}")) for n, g in tabs.items()}
        except Exception as e:  # a sheet made private or renamed must not stop the others
            print(f"  {key}: failed ({e}); kept the old copy if any")
            continue
        stamp = [t for rows in data.values() for _, t in rows[:12] if STAMP.search(t)][:2]
        with open(os.path.join(DIR, "sheets", key + ".json"), "w", encoding="utf-8") as h:
            json.dump({"label": label, "url": base, "fetched": time.strftime("%Y-%m-%d"), "stamp": stamp, "tabs": data}, h)
        print(f"  {key}: {label}: " + ", ".join(f"{n} {len(r)}" for n, r in data.items()) + f"\n    own version line: {stamp or 'none found'}")


def find(term, after=1, only=None):
    at, tabs = load()
    rx = re.compile(re.escape(term), re.I)
    sheets = []
    sd = os.path.join(DIR, "sheets")
    for f in sorted(os.listdir(sd)) if os.path.isdir(sd) else []:
        with open(os.path.join(sd, f), encoding="utf-8") as h:
            d = json.load(h)
        sheets.append(d)
        tabs.update({f"{f[:-5]}: {n}": r for n, r in d["tabs"].items()})
    for name, rows in tabs.items():
        if only and only.lower() not in name.lower():
            continue
        for i, (r, text) in enumerate(rows):
            if rx.search(text):
                print(f"[{name} r{r}] {text}")
                for r2, t2 in rows[i + 1:i + 1 + after]:
                    print(f"    [r{r2}] {t2}")
    print(f"(Destiny Data Compendium via Clarity, data as of {at})")
    for d in sheets:
        print(f"({d['label']}, fetched {d['fetched']}; its own version line: {' / '.join(d['stamp'])[:160] or 'none'}; community data that can lag patches)")


def parse_sets(rows):
    """Armor Perks rows: 'Name /  / Source / Kind | 2 Piece | Perk / text', then '4 Piece | Perk / text'."""
    sets, cur = {}, None
    for _, text in rows:
        parts = text.split(" | ")
        if len(parts) >= 3 and parts[1].startswith("2 Piece"):
            head = parts[0].split(" / ")
            cur = head[0].strip()
            sets[cur] = {"source": " ".join(x for x in head[1:] if x.strip()).strip(), "2": " | ".join(parts[2:]), "4": ""}
        elif cur and parts[0].startswith("4 Piece"):
            sets[cur]["4"] = " | ".join(parts[1:])
    return sets


def triggers(text):
    return [k for k, rx in TRIGGERS.items() if re.search(rx, text, re.I)]


def owned_sets(cls):
    """Set name -> {slot: best owned (tier, name)} from items.csv plus the manifest's set membership."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "destiny2"))
    import d2
    c = d2.creds()
    items, sdefs = d2.manifest(c, "DestinyInventoryItemDefinition"), d2.manifest(c, "DestinyEquipableItemSetDefinition")
    member = {}
    for h, d in items.items():
        s = d.get("equippingBlock", {}).get("equipableItemSetHash")
        if s:
            member[h] = sdefs.get(str(s), {}).get("displayProperties", {}).get("name", "")
    out = collections.defaultdict(dict)
    with open(os.path.join(HOME, "items.csv"), encoding="utf-8") as h:
        for r in csv.DictReader(h):
            s = member.get(r["itemHash"])
            if s and r["class"] == cls:
                slot = r["type"].split()[-1] if "Mark" not in r["type"] else "Mark"
                cur = out[s].get(slot)
                if not cur or int(r["gear_tier"] or 0) > cur[0]:
                    out[s][slot] = (int(r["gear_tier"] or 0), f"{r['name']} T{r['gear_tier']} " + next((p for p in r['perks'].split('; ') if p in ARCHETYPES), ""))
    return out


def sets_cmd(cls="Titan", want=None):
    at, tabs = load()
    sets = parse_sets(tabs["Armor Perks"])
    try:
        own = owned_sets(cls)
    except Exception as e:  # optional: works without it, just without ownership
        own, _ = {}, print(f"(ownership skipped: {e}; see SKILL.md, Owned gear)")
    norm = lambda s: re.sub(r"\W", "", s.lower())
    owned = {norm(k): v for k, v in own.items()}
    for name, s in sorted(sets.items()):
        t2, t4 = triggers(s["2"]), triggers(s["4"])
        if want and not any(want.lower() in t for t in t2 + t4):
            continue
        o = owned.get(norm(name), {})
        print(f"== {name} ({s['source']}) | owned {cls}: {len(o)} slots" + (": " + "; ".join(v[1] for v in o.values()) if o else ""))
        print(f"   2pc [{', '.join(t2) or '?'}] {s['2']}")
        if s["4"]:
            print(f"   4pc [{', '.join(t4) or '?'}] {s['4']}")
    print(f"(Destiny Data Compendium via Clarity, data as of {at})")


def score(build):
    """Per damage instance: product over buckets of (1 + sum(value * uptime)) for effects whose tags match.
    Same bucket adds, different buckets multiply (Bungie, The Edge of Fate: melee damage buffs add together).
    'dr' effects combine as 1 - prod(1 - value * uptime)."""
    eff = build["effects"]
    res = {}
    for inst, spec in build["instances"].items():
        tags = set(spec.get("tags", []))
        buckets = collections.defaultdict(lambda: [0.0, 0.0])
        for e in eff:
            if e.get("bucket") == "dr" or not tags & set(e.get("applies", [])):
                continue
            b = buckets[e["bucket"]]
            b[0] += e["value"] * e.get("uptime", 1)
            b[1] += e["value"]
        avg = peak = 1.0
        for a, p in buckets.values():
            avg, peak = avg * (1 + a), peak * (1 + p)
        res[inst] = {"base": spec.get("base"), "avg": round(avg, 3), "peak": round(peak, 3),
                     "buckets": {k: round(v[0], 3) for k, v in buckets.items()}}
    keep = 1.0
    for e in eff:
        if e.get("bucket") == "dr":
            keep *= 1 - e["value"] * e.get("uptime", 1)
    return res, round(1 - keep, 3)


def score_cmd(path):
    with open(path, encoding="utf-8") as h:
        build = json.load(h)
    res, dr = score(build)
    print(f"{'instance':24} {'base':>8} {'avg x':>7} {'peak x':>7} {'avg dmg':>9}  buckets (summed value x uptime)")
    for k, r in res.items():
        dmg = f"{r['base'] * r['avg']:.0f}" if r["base"] else "-"
        print(f"{k:24} {r['base'] or '-':>8} {r['avg']:>7} {r['peak']:>7} {dmg:>9}  {r['buckets']}")
    print(f"damage resist vs combatants (avg uptime): {dr:.1%}")
    unsourced = [e["name"] for e in build["effects"] if not e.get("src")]
    if unsourced:
        print("no source given: " + ", ".join(unsourced))


HERE = os.path.dirname(os.path.abspath(__file__))


def page(paths, out=None, title=None):
    builds = []
    for p in paths:
        with open(p, encoding="utf-8") as h:
            b = json.load(h)
        builds.append({"name": b.get("name") or os.path.splitext(os.path.basename(p))[0].replace("_", " "), "build": b})
    try:
        at, _ = load()
        foot = f"Values: Destiny Data Compendium via Clarity (data as of {at[:10]}) and the sources listed. "
    except SystemExit:
        foot = ""
    foot += ("The fight is a simple model (a pack every 15 s, kills spread through it), and uptimes without a trigger are "
             "estimates: use the page to rank builds, not as exact DPS. Made with d2-buildcalc.")
    data = {"title": title or (builds[0]["name"] if len(builds) == 1 else "Build comparison"), "builds": builds, "foot": foot}
    with open(os.path.join(HERE, "page.html"), encoding="utf-8") as h:
        html_ = h.read()
    with open(os.path.join(HERE, "engine.js"), encoding="utf-8") as h:
        engine = h.read()
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")  # no </script> inside the page's script
    html_ = html_.replace("/*ENGINE*/", engine, 1).replace("/*DATA*/", blob, 1)
    out = out or os.path.join(DIR, "page.html")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as h:
        h.write(html_)
    print(f"page: {len(builds)} builds -> {out}")


def engine_check(b):
    """The page's engine must give calc.py score's numbers for a build with no triggers. Needs node; skipped without."""
    import shutil, subprocess
    node = shutil.which("node")
    if not node:
        return print("engine check skipped: node not found")
    js = ("const {runBuild}=require(process.argv[1]);const r=runBuild(JSON.parse(process.argv[2]),"
          "{seconds:60,kills:4,enemies:6,grenade:12,orbEvery:2,target:'add'},{});"
          "console.log(JSON.stringify({inst:Object.fromEntries(Object.entries(r.inst).map(([k,v])=>[k,[v.avg,v.peak]])),dr:r.dr}))")
    r = json.loads(subprocess.run([node, "-e", js, os.path.join(HERE, "engine.js"), json.dumps(b)],
                                  capture_output=True, text=True, check=True).stdout)
    res, dr = score(b)
    for k, v in res.items():
        assert abs(r["inst"][k][0] - v["avg"]) < 1e-3 and abs(r["inst"][k][1] - v["peak"]) < 1e-3, (k, r, v)
    assert abs(r["dr"] - dr) < 1e-3, (r, dr)


def selftest():
    b = {"instances": {"slam": {"base": 100, "tags": ["melee"]}, "ign": {"base": 100, "tags": ["ignition"]}},
         "effects": [{"name": "a", "bucket": "melee", "value": 0.5, "applies": ["melee"]},
                     {"name": "b", "bucket": "melee", "value": 0.5, "uptime": 1, "applies": ["melee"]},
                     {"name": "w", "bucket": "debuff", "value": 0.15, "uptime": 0.5, "applies": ["melee", "ignition"]},
                     {"name": "r1", "bucket": "dr", "value": 0.5}, {"name": "r2", "bucket": "dr", "value": 0.5}]}
    r, dr = score(b)
    engine_check(b)
    assert r["slam"]["peak"] == 2.3 and r["slam"]["avg"] == round(2 * 1.075, 3), r  # same bucket adds: 2.0, not 2.25
    assert r["ign"]["avg"] == 1.075 and dr == 0.75, (r, dr)
    s = parse_sets([(1, "X /  / Raid | 2 Piece | P / On Melee Kill: boom"), (2, "4 Piece | Q / On Orb of Power pickup")])
    assert triggers(s["X"]["2"]) == ["melee kill"] and triggers(s["X"]["4"]) == ["orb pickup"], s
    assert sheet_rows("<tr><th>1</th><td>Rapid-Fire</td><td></td><td>870 &amp; up</td></tr><tr><td> </td></tr>") == [(1, "Rapid-Fire | 870 & up")]
    print("selftest ok")


def main(a):
    if not a:
        sys.exit(__doc__)
    flag = lambda f, d=None: a[a.index(f) + 1] if f in a else d
    pos = [x for i, x in enumerate(a) if not x.startswith("-") and (i == 0 or not a[i - 1].startswith("-"))]
    cmd = a[0]
    if cmd == "fetch":
        return fetch()
    if cmd == "find" and len(pos) > 1:
        return find(pos[1], int(flag("-A", 1)), flag("--tab"))
    if cmd == "sets":
        return sets_cmd(pos[1] if len(pos) > 1 else "Titan", flag("--trigger"))
    if cmd == "score" and len(pos) > 1:
        return score_cmd(pos[1])
    if cmd == "page" and len(pos) > 1:
        return page(pos[1:], flag("-o"), flag("--title"))
    if cmd == "selftest":
        return selftest()
    sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
