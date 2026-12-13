"""Builds data/shields.json, the data file of the map of civilians used as shields, from source/human_shields.json.

Use: python3 tools/build_shields.py [source/human_shields.json] [data/shields.json] [date of the data, YYYY-MM-DD]

The source holds the cases as made for the earlier site (jaspertrp/iran-human-shields): {asOf, texts, records}.
This writes the same shape the map app reads for the protests (rows, strings, xposts), plus "extra": the details of
each case (evidence, who was put at risk, the strike, the law, its photos), and "texts", the shared notes they refer to.
"""
import datetime
import json
import os
import re
import sys

# The kinds of place, in the order of the kind codes in the data file. Colours as on the earlier site.
KINDS = [
    ("school", "Forces in a school", "Schools", "#f2c14e"),
    ("hospital", "Forces in a hospital or clinic", "Hospitals and clinics", "#ff5a5f"),
    ("mosque", "Forces in a mosque", "Mosques", "#4cc9f0"),
    ("sport", "Forces in a stadium or sports hall", "Stadiums and sports halls", "#b388ff"),
    ("univ", "Forces in a university or dormitory", "Universities and dormitories", "#7bd389"),
    ("civil", "Forces in another civilian building", "Other civilian buildings", "#c3cad6"),
    ("launch", "Weapons among homes", "Weapons among homes", "#ff8c42"),
    ("prison", "Prisoners kept at risk", "Prisoners kept at risk", "#e07be0"),
    ("child", "Children at checkpoints or armed", "Children at checkpoints", "#ff9ecf"),
    ("display", "Missiles shown among crowds", "Missiles among crowds", "#d4a373"),
    ("chain", "Human chains at threatened sites", "Human chains at threatened sites", "#3a86ff"),
]
KIND = {k[0]: i for i, k in enumerate(KINDS)}
PERIOD_SHORT = {
    "Before the Twelve-Day War (May 2025)": "May 2025", "Twelve-Day War (Jun 2025)": "June 2025 war",
    "January 2026 crackdown": "January 2026 crackdown", "Pre-war (Feb 2026)": "February 2026",
    "US-Israel war (28 Feb - 7 Apr 2026)": "2026 war (28 Feb - 7 Apr)", "Ceasefire and after (Apr - Dec 2026)": "After the ceasefire",
}
FIRST = datetime.date(2025, 5, 1)


def rule_key(link):
    """The form a post has in the embed rules: t.me/channel/123 or x.com/account/status/123."""
    return re.sub(r"^https?://(www\.|mobile\.)?", "", link).replace("twitter.com/", "x.com/").split("?")[0].rstrip("/")


def main(source, target, today):
    with open(source, encoding="utf-8") as f:
        raw = json.load(f)
    rules_path = os.path.join(os.path.dirname(os.path.abspath(source)), "human_shields_embed_rules.json")
    rules = json.load(open(rules_path, encoding="utf-8")) if os.path.exists(rules_path) else {"noembed": {}, "warn": {}}
    strings, index = [], {}

    def sid(text):
        text = text or ""
        if text not in index:
            index[text] = len(strings)
            strings.append(text)
        return index[text]

    rows, xposts, extra, seen = [], {}, {}, set()
    for r in raw["records"]:
        number = int(r["id"].split("-")[1])
        if number in seen:
            sys.exit("doubled case id " + r["id"])
        seen.add(number)
        if r["cat"] not in KIND:
            sys.exit("%s: unknown kind %r" % (r["id"], r["cat"]))
        date = datetime.date.fromisoformat(r["date"] if r["dp"] == "day" else r["date"] + "-01")
        links = [s["u"] for s in r["src"]]
        posts = []
        for m in r["media"]:
            if m.get("f"):
                continue
            if m["u"] not in links:
                links.append(m["u"])
            if m.get("emb"):
                caption = m["p"] + (" (" + m["len"] + ")" if m.get("len") else "")
                posts.append(["", m["u"], "", caption, ""])
        for link in links:
            key = rule_key(link)
            if key in rules.get("noembed", {}):
                posts.append(["", link, "", rules["noembed"][key], "Only linked"])
            elif key in rules.get("warn", {}):
                posts.append(["", link, "", "Warning: " + rules["warn"][key], ""])
        if posts:
            xposts[str(number)] = posts
        rows.append([number, (date - FIRST).days, r["lat"], r["lon"], KIND[r["cat"]], 0 if r["dp"] == "day" else 1, 0,
                     sid(r["site"]), sid(r["prov"]), sid("Iran"), sid(r["desc"]), sid(r["by"]), sid(" | ".join(links)),
                     sid(r["evr"]), sid(""), 0])
        location = (r["geo"] or "") + (" (within about %s)" % (("%d km" % round(r["unc"] / 1000)) if r["unc"] >= 1000 else ("%d m" % r["unc"])) if r["unc"] else "")
        facts = [[k, v] for k, v in [
            ("Case", r["id"]), ("What it is", r["conduct"]), ("Town", r["city"]), ("Forces named", r["actors"]),
            ("Put at risk", r["who"]), ("Also at risk", r["who2"]), ("Period", PERIOD_SHORT.get(r["period"], r["period"])),
            ("Location", location), ("Kind of source", r["stype"]), ("Verification", r["verif"]),
            ("Strike", " ".join(x for x in [r["strike"], r["cas"]] if x) or r["struck"]),
        ] if v]
        groups = [[title, [[s["o"], s["u"]] for s in items]] for title, items in [
            ("Reports of the same pattern nearby", r["corr"]), ("What the other side says", r["other"]), ("Reports of the strike", r["ssrc"]),
        ] if items]
        badges = [r["ev"] + " evidence"] + (["Put at risk: " + r["who"]] if r["who"] else []) + ([r["kids"]] if r["kids"] else []) + \
            ([{"Yes": "Site struck", "Nearby": "Strike nearby"}.get(r["struck"], "Strike reported")] if r["struck"] else [])
        photos = [{k: m[k] for k in ("f", "v", "c", "cr", "l", "u", "p", "w", "h") if m.get(k)} for m in r["media"] if m.get("f")]
        for p in photos:
            p["f"] = "media/shields/" + os.path.basename(p["f"])
            if p.get("v"):
                p["v"] = "media/shields/" + os.path.basename(p["v"])
        extra[str(number)] = {k: v for k, v in {
            "ref": r["id"], "badges": badges, "harm": r["harm"], "check": r["check"],
            "whonote": r["whonote"], "facts": facts, "groups": groups, "photos": photos,
        }.items() if v}
        # more, frame and legal point into texts; 0 is the first text, so only a missing one is left out.
        for k in ("more", "frame", "legal"):
            if r.get(k) is not None:
                extra[str(number)][k] = r[k]
    rows.sort(key=lambda row: (row[1], row[0]))
    out = {"asOf": today, "first": FIRST.isoformat(), "strings": strings, "rows": rows, "xposts": xposts, "extra": extra, "texts": raw["texts"]}
    with open(target, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("cases", len(rows), "| on the map", sum(1 for r in rows if r[2] is not None), "| with posts", len(xposts), "| photos and videos on the site", sum(len(e.get("photos", [])) for e in extra.values()))


if __name__ == "__main__":
    args = sys.argv[1:]
    main(args[0] if len(args) > 0 else "source/human_shields.json",
         args[1] if len(args) > 1 else "data/shields.json",
         args[2] if len(args) > 2 else datetime.date.today().isoformat())
