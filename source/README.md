# The protest data

These two files are the data of the map. Everything in `data/protests.json` and `feed.xml` is built from them. Change a row here, and the map follows: a GitHub Action checks the files and rebuilds the site data after every change to this folder.

Until 13 December 2026 the data was kept in a Fibery database; that copy is frozen and no longer updated.

## protests.csv

One row per protest. UTF-8, comma-separated, with double quotes around fields that hold a comma or a quote.

| Column | What it holds |
| --- | --- |
| `row_id` | A whole number that never changes and is never reused. A new row takes the highest `row_id` in the file plus one. The site links to a protest by this number (`#/protest/12505`). |
| `name` | The place: a city or town, with a venue in brackets when the protest has one, for example `Tehran (University of Tehran)` or `Karaj (MAPNA Locomotive)`. |
| `date` | The day of the protest, `YYYY-MM-DD`. |
| `country` | The country, in English. |
| `province` | Province or state. |
| `scope` | The kind of protest, one of: `Inside Iran`, `Strikes / economic protests – inside Iran`, `Prison hunger strike`, `Graffiti – inside Iran`, `Posters / stickers – inside Iran`, `Diaspora / abroad`, `Graffiti – abroad`. `Regime supporters protesting – inside Iran` is for rallies of the regime's own camp (hardliners, Basij, shroud-wearers) against its leaders or policies: shown on the map in green, never counted with the protests. Two more are kept but not shown on the map: `Non-Iranian celebration (Khamenei's death)` and `Regime images torn down – abroad`. |
| `state` | Empty for a reported protest, or: `Inferred` (the day comes from the time the report was posted, or is worked out from it), `Attempted` (the rally was banned or blocked), `Uncertain` (kept for the record, not shown on the map). |
| `javid_shah` | `Chanted`, `Written (graffiti)`, `Not stated`, or empty. |
| `what_happened` | One line in English on what happened. For a strike or economic protest: one row per city per day, each group as `Group: action`, separated by `;`, for example `Retirees (telecom): rally over pensions and benefits; Workers (steel): strike`. |
| `source` | The name of the source, for example `HRANA (Telegram)`. |
| `source_urls` | One or more links, separated by ` \| `. Every row has at least one. |
| `confirmation` | How the place and day are known, for example `Report on a labour or retirees' channel naming the place and the day`. A row whose confirmation starts with `Event listing only` is shown as Announced. |
| `javid_shah_source` | Where the Javid Shah chant or slogan is reported, if not in the main source. |
| `lat`, `lon` | Latitude and longitude in decimal degrees. Empty only for a row that cannot be placed; such a row is not on the map. |

## x_posts.csv

Posts on X that show a protest. They appear in the protest's panel under "Posts and videos".

| Column | What it holds |
| --- | --- |
| `row_id` | The protest the post belongs to; `0` for a post not yet linked to a protest. |
| `account` | The account, for example `@IranIntl`. |
| `link` | The address of the post. |
| `posted` | The day it was posted, `YYYY-MM-DD`. |
| `text` | A short description in English. |
| `status` | `Available`, or for example `Removed` when the post was gone when checked. |

## Rules

- A protest by Iranians, with a place and a day, reported by a public source. Not counted: pro-regime rallies, anti-war protests, protests by non-Iranians.
- Regime supporters protesting against the regime's own leaders or policies (for example hardliners against negotiations or against the government's hijab policy) are kept as their own kind, shown in green and left out of every count. Rallies for the regime, such as the nightly state rallies, are not kept.
- One protest per place, per day, per kind.
- Text copied from NCRI statements is not kept here; such rows carry a plain line and the link to the statement.

## Checking and building by hand

```
python3 tools/check_source.py              # stops on errors, warns on doubles and rows without coordinates
python3 tools/build_data.py                # writes data/protests.json and feed.xml
python3 tools/linkedin/make_image.py       # draws iran_protests_linkedin.png
```
