"""Checks the files in source/ before the site is built. Stops with a list of problems if any row is wrong.

Use: python3 tools/check_source.py [source folder]

Errors (the build stops):
  - a row_id that is not a whole number, or that appears twice
  - an empty name, a date that is not YYYY-MM-DD, or a date before 28 December 2025
  - a scope, state or javid_shah value that is not in the lists below
  - a latitude or longitude that is not a number, or only one of the two
  - a row without source_urls
  - an X post whose row_id is not in protests.csv (row_id 0 is a post not yet linked to a protest)
Warnings (printed, the build goes on):
  - two rows with the same name, date and scope (one protest per place, per day, per kind)
  - a row that is not marked Uncertain but has no coordinates, so it is not on the map
"""
import collections
import csv
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_data import PROTEST_FIELDS, POST_FIELDS  # noqa: E402

SCOPES = {
    "Inside Iran", "Diaspora / abroad", "Strikes / economic protests – inside Iran", "Prison hunger strike",
    "Graffiti – inside Iran", "Graffiti – abroad", "Posters / stickers – inside Iran",
    "Non-Iranian celebration (Khamenei's death)", "Regime images torn down – abroad",
    "Regime supporters protesting – inside Iran",
}
STATES = {"", "Inferred", "Uncertain", "Attempted"}
JAVID_SHAH = {"", "Not stated", "Chanted", "Written (graffiti)"}
FIRST = datetime.date(2025, 12, 28)


def number(text):
    try:
        float(text)
        return True
    except ValueError:
        return False


def main(folder):
    errors, warnings = [], []
    with open(os.path.join(folder, "protests.csv"), encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        if next(reader) != PROTEST_FIELDS:
            sys.exit("protests.csv: the columns must be " + ", ".join(PROTEST_FIELDS))
        rows = [r for r in reader if r]
    ids, keys = collections.Counter(), collections.defaultdict(list)
    for line, r in enumerate(rows, start=2):
        if len(r) != len(PROTEST_FIELDS):
            errors.append("protests.csv line %d: %d columns instead of %d" % (line, len(r), len(PROTEST_FIELDS)))
            continue
        row = dict(zip(PROTEST_FIELDS, r))
        where = "protests.csv line %d (row %s)" % (line, row["row_id"])
        if not row["row_id"].isdigit():
            errors.append(where + ": row_id must be a whole number")
        ids[row["row_id"]] += 1
        if not row["name"].strip():
            errors.append(where + ": name is empty")
        try:
            if datetime.date.fromisoformat(row["date"]) < FIRST:
                errors.append(where + ": date is before 28 December 2025")
        except ValueError:
            errors.append(where + ": date must be YYYY-MM-DD")
        if row["scope"] not in SCOPES:
            errors.append(where + ": unknown scope %r" % row["scope"])
        if row["state"] not in STATES:
            errors.append(where + ": unknown state %r" % row["state"])
        if row["javid_shah"] not in JAVID_SHAH:
            errors.append(where + ": unknown javid_shah %r" % row["javid_shah"])
        lat, lon = row["lat"].strip(), row["lon"].strip()
        if bool(lat) != bool(lon) or (lat and not (number(lat) and number(lon))):
            errors.append(where + ": lat and lon must both be numbers, or both empty")
        elif not lat and row["state"] != "Uncertain":
            warnings.append(where + ": no coordinates, so it is not on the map")
        if not row["source_urls"].strip():
            errors.append(where + ": source_urls is empty")
        keys[(row["name"].strip(), row["date"], row["scope"])].append(row["row_id"])
    for row_id, count in ids.items():
        if count > 1:
            errors.append("protests.csv: row_id %s appears %d times" % (row_id, count))
    for (name, date, scope), same in keys.items():
        if len(same) > 1 and name != "Unknown":
            warnings.append("same place, day and kind: %s, %s, %s (rows %s)" % (name, date, scope, ", ".join(same)))

    with open(os.path.join(folder, "x_posts.csv"), encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        if next(reader) != POST_FIELDS:
            sys.exit("x_posts.csv: the columns must be " + ", ".join(POST_FIELDS))
        for line, r in enumerate(reader, start=2):
            if r and r[0] != "0" and r[0] not in ids:
                errors.append("x_posts.csv line %d: row %s is not in protests.csv" % (line, r[0]))

    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("error:", e)
    print("%d protests, highest row_id %d, %d warnings, %d errors" % (
        len(rows), max((int(i) for i in ids if i.isdigit()), default=0), len(warnings), len(errors)))
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "source")
