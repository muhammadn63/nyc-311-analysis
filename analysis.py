"""NYC 311 service requests, August 2026: the numbers and charts behind README.md.

Usage:
    python analysis.py path/to/nyc311.db

The database is built from the NYC Open Data CSV export with load_311.py from
TalkToData (https://github.com/muhammadn63/TalkToData); a slim copy is in that
repo at demo_data/nyc311.db. Every number in README.md is printed by this script.
"""
import sqlite3
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# 2020 Census population by borough (U.S. Census Bureau).
POPULATION = {"BRONX": 1_472_654, "BROOKLYN": 2_736_074, "MANHATTAN": 1_694_251,
              "QUEENS": 2_405_464, "STATEN ISLAND": 495_747}
# August 2026 starts on a Saturday: Sat, Sun and Mon occur 5 times, Tue-Fri 4 times.
DAYS_IN_MONTH = {"0": 5, "1": 5, "2": 4, "3": 4, "4": 4, "5": 4, "6": 5}   # strftime %w, 0 = Sunday
EARLY = "2026-08-16"   # requests created Aug 1-15 had at least 2.5 weeks to close before the export

BLUE, GRAY, TEXT, MUTED, GRID = "#257de0", "#c9c9c9", "#191919", "#666666", "#e6e6e6"
CHARTS = Path(__file__).parent / "charts"


def style(ax, title, subtitle):
    ax.set_title(title, loc="left", fontsize=13, color=TEXT, fontweight="bold", pad=24)
    ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9.5, color=MUTED)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9.5, length=0)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    CHARTS.mkdir(exist_ok=True)
    fig.savefig(CHARTS / name, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def hbar(labels, values, colors, title, subtitle, xlabel, fmt, name):
    fig, ax = plt.subplots(figsize=(8, 0.48 * len(labels) + 1.4))
    y = range(len(labels))[::-1]
    ax.barh(list(y), values, color=colors, height=0.55)
    ax.set_yticks(list(y), labels, color=TEXT)
    for yi, v in zip(y, values):
        ax.text(v, yi, "  " + fmt(v), va="center", fontsize=9.5, color=TEXT)
    ax.set_xlabel(xlabel, color=MUTED, fontsize=9.5)
    ax.set_xlim(0, max(values) * 1.15)
    style(ax, title, subtitle)
    save(fig, name)


def main(db_path):
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    q = lambda sql, *a: con.execute(sql, a).fetchall()   # noqa: E731

    total, = q("SELECT COUNT(*) FROM service_requests")[0]
    snapshot, = q("SELECT MAX(closed_date) FROM service_requests")[0]
    print(f"Requests: {total:,} (created August 2026); latest closed date in export: {snapshot}")

    # 1. Volume and mix
    noise, = q("SELECT COUNT(*) FROM service_requests WHERE complaint_type LIKE 'Noise%'")[0]
    nypd, = q("SELECT COUNT(*) FROM service_requests WHERE agency = 'NYPD'")[0]
    online, = q("SELECT COUNT(*) FROM service_requests WHERE open_data_channel_type IN ('ONLINE','MOBILE')")[0]
    print(f"Noise: {noise:,} ({100*noise/total:.1f}%); NYPD handled {100*nypd/total:.1f}%; "
          f"online or app: {100*online/total:.1f}%")
    print("Top complaint types:", q("SELECT complaint_type, COUNT(*) FROM service_requests "
                                    "GROUP BY 1 ORDER BY 2 DESC LIMIT 5"))

    # 2. Boroughs per 10,000 residents
    rows = []
    for b, pop in POPULATION.items():
        n, hpd, nz, park = q(
            "SELECT COUNT(*), SUM(agency='HPD'), SUM(complaint_type LIKE 'Noise%'), "
            "SUM(complaint_type IN ('Illegal Parking','Blocked Driveway')) "
            "FROM service_requests WHERE borough = ?", b)[0]
        rows.append((b, n, *(round(x / pop * 10_000) for x in (n, hpd, nz, park))))
    print("Borough | requests | per 10k: all, housing (HPD), noise, parking")
    for r in rows:
        print("  ", r)
    rows.sort(key=lambda r: -r[3])
    hbar([r[0].title() for r in rows], [r[3] for r in rows],
         [BLUE if r[0] == "BRONX" else GRAY for r in rows],
         "The Bronx files the most housing complaints per resident",
         "HPD (housing) requests per 10,000 residents, August 2026",
         "Requests per 10,000 residents (2020 Census population)", lambda v: f"{v:.0f}",
         "1_housing_per_capita.png")

    # 3. Speed by agency
    agencies = [a for a, _ in q("SELECT agency, COUNT(*) FROM service_requests "
                                "GROUP BY 1 ORDER BY 2 DESC LIMIT 8")]
    speed = []
    for a in agencies:
        hours = [h for h, in q("SELECT hours_to_close FROM service_requests "
                               "WHERE agency = ? AND hours_to_close IS NOT NULL", a)]
        n_early, open_early = q("SELECT COUNT(*), SUM(closed_date IS NULL) FROM service_requests "
                                "WHERE agency = ? AND created_date < ?", a, EARLY)[0]
        speed.append((a, statistics.median(hours) / 24, 100 * open_early / n_early))
    print("Agency | median days to close | % of Aug 1-15 requests still open at export")
    for s in speed:
        print(f"   {s[0]:6} {s[1]:6.1f} {s[2]:5.1f}%")
    speed.sort(key=lambda s: -s[1])
    hbar([s[0] for s in speed], [s[1] for s in speed],
         [BLUE if s[0] == "HPD" else GRAY for s in speed],
         "Housing requests take a week; police requests, about an hour",
         "Median days from request to closed, 8 busiest agencies (closed requests only)",
         "Median days to close", lambda v: f"{v:.1f}", "2_days_to_close_by_agency.png")

    # 4. HPD: heat vs. everything else
    hpd_types = []
    for t, n in q("SELECT complaint_type, COUNT(*) FROM service_requests WHERE agency = 'HPD' "
                  "GROUP BY 1 ORDER BY 2 DESC LIMIT 8"):
        hours = [h for h, in q("SELECT hours_to_close FROM service_requests WHERE agency = 'HPD' "
                               "AND complaint_type = ? AND hours_to_close IS NOT NULL", t)]
        hpd_types.append((t, n, statistics.median(hours) / 24))
    print("HPD type | requests | median days:", [(t, n, round(d, 1)) for t, n, d in hpd_types])
    hpd_types.sort(key=lambda r: -r[2])
    hbar([t.title().replace("/", " / ") for t, _, _ in hpd_types], [d for _, _, d in hpd_types],
         [BLUE if t == "HEAT/HOT WATER" else GRAY for t, _, _ in hpd_types],
         "Heat complaints close in 2 days; other housing problems take 6-9",
         "HPD median days to close by complaint type (8 most common), August 2026",
         "Median days to close", lambda v: f"{v:.1f}", "3_hpd_days_by_type.png")

    # 5. Noise by hour, and weekend vs weekday (per day, because August has 5 Sat/Sun/Mon)
    by_hour = dict(q("SELECT CAST(strftime('%H', created_date) AS INTEGER), COUNT(*) "
                     "FROM service_requests WHERE complaint_type LIKE 'Noise%' GROUP BY 1"))
    by_dow = dict(q("SELECT strftime('%w', created_date), COUNT(*) FROM service_requests "
                    "WHERE complaint_type LIKE 'Noise%' GROUP BY 1"))
    per_day = {d: by_dow[d] / DAYS_IN_MONTH[d] for d in by_dow}
    weekend = (by_dow["0"] + by_dow["6"]) / 10
    weekday = sum(by_dow[d] for d in "12345") / 21
    night = sum(by_hour[h] for h in (21, 22, 23, 0, 1))
    print(f"Noise 9pm-2am: {100*night/noise:.1f}% of noise requests; peak hour "
          f"{max(by_hour, key=by_hour.get)}:00")
    print(f"Noise per day: weekend {weekend:,.0f} vs weekday {weekday:,.0f} "
          f"({weekend/weekday:.1f}x); by weekday {({k: round(v) for k, v in sorted(per_day.items())})}")

    fig, ax = plt.subplots(figsize=(8, 3.6))
    hours = list(range(24))
    ax.bar(hours, [by_hour.get(h, 0) for h in hours], width=0.7,
           color=[BLUE if h in (21, 22, 23, 0, 1) else GRAY for h in hours])
    ax.set_xticks(hours[::3], ["12am", "3am", "6am", "9am", "12pm", "3pm", "6pm", "9pm"])
    ax.set_ylabel("Noise requests (August total)", color=MUTED, fontsize=9.5)
    style(ax, f"{100*night/noise:.0f}% of noise complaints come in between 9pm and 2am",
          "Noise requests by hour created, August 2026 (all noise types)")
    ax.grid(axis="x", visible=False)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    save(fig, "4_noise_by_hour.png")
    print(f"Charts saved to {CHARTS}/")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
