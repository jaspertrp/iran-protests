"""Draws the LinkedIn picture of the map: Iran with every place that had a protest, and the cities abroad linked to Tehran.

Use: python3 tools/linkedin/make_image.py [source/protests.csv] [output .png]
     (defaults: source/protests.csv, iran_protests_linkedin.png in the current folder)

Needs: geopandas, matplotlib, numpy, pillow, and the Inter font installed.
The counts in the picture come from protests.csv (rows marked Uncertain left out): the total is every protest the site
shows; the places inside Iran; and the cities and countries abroad, which also count the celebrations by non-Iranians
of Khamenei's death and the regime images torn down abroad.
world.geojson is Natural Earth 1:110m (public domain); flag.png is the lion-and-sun flag.
"""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = sys.argv[1] if len(sys.argv) > 1 else "source/protests.csv"
OUT = sys.argv[2] if len(sys.argv) > 2 else "iran_protests_linkedin.png"

# point groups: i inside Iran, g wall slogans and posters in Iran, p prison hunger strikes, a abroad
GROUP = {"Inside Iran": "i", "Strikes / economic protests – inside Iran": "i", "Posters / stickers – inside Iran": "g",
         "Graffiti – inside Iran": "g", "Prison hunger strike": "p", "Diaspora / abroad": "a", "Graffiti – abroad": "a",
         "Regime images torn down – abroad": "a", "Non-Iranian celebration (Khamenei's death)": "a"}
# The total is the number of protests the site shows. The dots and the cities abroad also include the
# celebrations by non-Iranians and the regime images torn down abroad; the countries include the images torn down.
ON_SITE = {"Inside Iran", "Strikes / economic protests – inside Iran", "Posters / stickers – inside Iran", "Graffiti – inside Iran",
           "Prison hunger strike", "Diaspora / abroad", "Graffiti – abroad"}
COUNTRY_SCOPES = ("Diaspora / abroad", "Graffiti – abroad", "Regime images torn down – abroad")
N_EV, countries, points = 0, set(), []
with open(SOURCE, encoding="utf-8", newline="") as f:
    for r in csv.DictReader(f):
        if r["state"] == "Uncertain" or r["scope"] not in GROUP or not r["date"]:
            continue
        N_EV += r["scope"] in ON_SITE
        if r["scope"] in COUNTRY_SCOPES:
            countries.add(r["country"])
        if r["lat"] and r["lon"]:
            points.append((round(float(r["lat"]), 4), round(float(r["lon"]), 4), GROUP[r["scope"]]))
N_CTY = len(countries)
import warnings; warnings.filterwarnings("ignore")
import geopandas as gpd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.collections import LineCollection
from shapely.geometry import Point
from pyproj import Transformer
import numpy as np
import matplotlib.patheffects as pe
from PIL import Image
from collections import defaultdict

for f in fm.findSystemFonts():
    if "Inter" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Inter"

BG, LAND, EDGE = "#0b0f17", "#1a2130", "#2c3548"
RED, GOLD, WHITE, MUTED = "#ff3b3b", "#f2c14e", "#f4f1ea", "#8a93a6"
TEH = (51.389, 35.689)

# merge every kind of event into two groups: inside Iran (red) and abroad (gold)
agg = {"in": defaultdict(int), "ab": defaultdict(int)}
for la, lo, g in points:
    if la == 0 and lo == 0: continue
    grp = "in" if g in "igp" else "ab"
    r = 2 if grp == "in" else 1      # abroad: merge suburbs and spelling variants of one city (0.1 degree)
    k = (round(la + 1e-9, r), round(lo + 1e-9, r))
    agg[grp][k] += 1
ir = [(k[0], k[1], d) for k, d in agg["in"].items()]
ab = [(k[0], k[1], d) for k, d in agg["ab"].items()]

world = gpd.read_file(os.path.join(HERE, "world.geojson"))
iran = world[world.name == "Iran"]

W, H = 2125 / 250, 2657 / 250
fig = plt.figure(figsize=(W, H), dpi=250, facecolor=BG)
def txt(s, x, y, size, w="normal", c=WHITE, ha="left", **k):
    fig.text(x, y, s, fontsize=size, fontweight=w, color=c, ha=ha, va="top", **k)

# flag, top right, fully inside the frame
flag = Image.open(os.path.join(HERE, "flag.png")).convert("RGBA")
fw = 0.25; fh = fw * W / H * flag.size[1] / flag.size[0]
fa = np.array(flag).astype(float) / 255
ramp = np.clip(np.linspace(-0.15, 1.6, fa.shape[1]), 0, 1) ** 1.4   # fade the left end into the background
fa[:, :, 3] *= ramp[None, :]
fax = fig.add_axes([0.70, 0.975 - fh, fw, fh]); fax.imshow(fa); fax.axis("off")

txt("INSIDE IRAN AND AROUND THE WORLD SINCE 28 DECEMBER 2025", 0.06, 0.972, 8.5, "semibold", MUTED)
txt("Iranians stand united", 0.06, 0.952, 27, "bold")
txt("against the regime", 0.06, 0.913, 27, "bold")

# Iran panel
ax = fig.add_axes([0.05, 0.505, 0.90, 0.355]); ax.set_facecolor(BG)
world.plot(ax=ax, color=BG, edgecolor=EDGE, linewidth=0.4)
for lw, a in [(14, 0.04), (8, 0.06), (4, 0.10)]:
    iran.boundary.plot(ax=ax, color=RED, linewidth=lw, alpha=a)
iran.plot(ax=ax, color=LAND, edgecolor="#55607a", linewidth=1.0)
x = [p[1] for p in ir]; y = [p[0] for p in ir]; d = np.array([p[2] for p in ir])
sz = 6 + 4.2 * np.sqrt(d)
ax.scatter(x, y, s=sz * 6, color=RED, alpha=0.08, linewidths=0)
ax.scatter(x, y, s=sz * 2.2, color=RED, alpha=0.18, linewidths=0)
ax.scatter(x, y, s=sz * 0.55, color="#ff7b6b", alpha=0.95, linewidths=0)
ax.text(51.4, 38.7, "Caspian Sea", color="#4a5570", fontsize=8, style="italic", ha="center")
ax.text(50.3, 27.3, "Persian Gulf", color="#4a5570", fontsize=8, style="italic", ha="center")
ax.set_xlim(43.6, 63.8); ax.set_ylim(24.8, 39.9); ax.set_aspect(1.18); ax.axis("off")

# stats
def stat(n, label, xx, c):
    txt(n, xx, 0.497, 28, "bold", c)
    txt(label, xx, 0.449, 10, c=MUTED)
stat(f"{N_EV:,}", "protests", 0.06, WHITE)
stat(f"{len(ir):,}", "places inside Iran", 0.375, RED)
stat(f"{len(ab):,}", f"cities abroad, {N_CTY} countries", 0.64, GOLD)

txt("One voice, everywhere", 0.06, 0.408, 15, "bold")
txt(f"Iranians abroad protested with them in {len(ab)} cities across {N_CTY} countries, on every inhabited continent", 0.06, 0.385, 9.5, c=MUTED)

# world map, curved links from Tehran (drawn in the map plane, so nothing runs along the map edge)
ax2 = fig.add_axes([0.03, 0.105, 0.94, 0.255]); ax2.set_facecolor(BG)
crs = "+proj=eqearth +lon_0=20"
w2 = world[world.name != "Antarctica"].to_crs(crs)
w2.plot(ax=ax2, color=LAND, edgecolor=EDGE, linewidth=0.3)
ir2 = w2[w2.name == "Iran"]
for lw, a in [(6, 0.10), (3, 0.2)]:
    ir2.boundary.plot(ax=ax2, color=RED, linewidth=lw, alpha=a)
ir2.plot(ax=ax2, color="#c0262c", edgecolor=RED, linewidth=0.6)
tr = Transformer.from_crs(4326, crs, always_xy=True)
tx, ty = tr.transform(*TEH)
segs = []
t = np.linspace(0, 1, 60)[:, None]
for la, lo, dd in ab:
    if abs(lo - TEH[0]) < 2.5 and abs(la - TEH[1]) < 2.5: continue
    X, Y = tr.transform(lo, la)
    p0, p2 = np.array([tx, ty]), np.array([X, Y])
    v = p2 - p0; L = np.hypot(*v)
    nrm = np.array([-v[1], v[0]]) / L
    if nrm[1] < 0: nrm = -nrm               # always bow northwards
    p1 = (p0 + p2) / 2 + nrm * L * 0.22
    c = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2
    segs.append(c)
ax2.add_collection(LineCollection(segs, colors=GOLD, linewidths=1.6, alpha=0.035))
ax2.add_collection(LineCollection(segs, colors=GOLD, linewidths=0.35, alpha=0.30))
g = gpd.GeoSeries([Point(p[1], p[0]) for p in ab], crs=4326).to_crs(crs)
da = np.array([p[2] for p in ab]); s2 = 2 + 2.2 * np.sqrt(da)
ax2.scatter(g.x, g.y, s=s2 * 5, color=GOLD, alpha=0.10, linewidths=0, zorder=4)
ax2.scatter(g.x, g.y, s=s2, color=GOLD, alpha=0.95, linewidths=0, zorder=4)
ax2.scatter([tx], [ty], s=30, color=WHITE, zorder=6, linewidths=0)
for name, lo, la, dx, dy, ha in [("Tehran", 51.39, 35.69, 0, -9, "center"), ("Los Angeles", -118.24, 34.05, -5, -3, "right"), ("Toronto", -79.38, 43.65, -5, 4, "right"),
                                  ("London", -0.13, 51.51, -5, 3, "right"), ("Stockholm", 18.07, 59.33, 0, 6, "center"), ("Sydney", 151.2, -33.87, 5, -3, "left"),
                                  ("Cape Town", 18.42, -33.92, 5, -3, "left"), ("Tokyo", 139.69, 35.68, 5, 0, "left"), ("Santiago", -70.65, -33.45, -5, 0, "right"), ("Auckland", 174.76, -36.85, 5, -4, "left")]:
    X, Y = tr.transform(lo, la)
    ax2.annotate(name, (X, Y), xytext=(dx, dy), textcoords="offset points", color=WHITE if name == "Tehran" else "#c9cfdb", fontsize=6.5, ha=ha, va="center", fontweight="bold" if name == "Tehran" else "normal", zorder=7, path_effects=[pe.withStroke(linewidth=2.4, foreground=BG)])
ax2.axis("off"); ax2.set_aspect("equal")
xmin, ymin, xmax, ymax = w2.total_bounds
top = max(sg[:, 1].max() for sg in segs)
ax2.set_xlim(xmin, xmax); ax2.set_ylim(ymin, max(ymax, top) * 1.02)

# legend + footer
fig.patches.append(plt.Circle((0.07, 0.074), 0.006, color=RED, transform=fig.transFigure))
txt("protests inside Iran", 0.085, 0.080, 8.5, c=MUTED)
fig.patches.append(plt.Circle((0.33, 0.074), 0.006, color=GOLD, transform=fig.transFigure))
txt("protests abroad, linked to Tehran", 0.345, 0.080, 8.5, c=MUTED)
txt("bigger dot = more days with protests", 0.94, 0.080, 8.5, c=MUTED, ha="right")
txt("Only protests reported with a place and a date are counted, so the real number is far higher. Protests include rallies, strikes and wall slogans.", 0.06, 0.052, 7.3, c=MUTED)
txt("Sources: HRANA, Hengaw, Wikipedia, Crowd Counting Consortium, Vahid Online, NCRI, Iran International, IranWire, union channels, X, Instagram, local news.", 0.06, 0.036, 7.3, c=MUTED)
txt("Map: Jasper Roest - The Right Place", 0.06, 0.018, 8.5, "bold", WHITE)

fig.savefig(OUT, dpi=250, facecolor=BG)
print("png", len(ir), len(ab), len(segs))
