# NYC 311 in August 2026: who complains, about what, and how fast the city responds

An analysis of **328,400 NYC 311 service requests** created in August 2026 (NYC Open Data), written in SQL and Python. Every number below is printed by [`analysis.py`](analysis.py).

## Summary

- **Housing is the slowest service, and the Bronx needs it most.** The Bronx files 117 housing complaints per 10,000 residents, 3.5 times the rate in Queens. Those complaints take a median of 7 days to close, and 1 in 4 from the first half of August was still open in early September.
- **Heat gets fixed fast; everything else in housing waits.** Heat and hot water complaints close in a median of 1.9 days. Unsanitary conditions, the most common housing complaint, take 9.4 days.
- **Noise is a weekend-night problem.** 47% of noise complaints arrive between 9pm and 2am, and a weekend day gets 2.2 times as many as a weekday.

## The data

- **Source:** NYC Open Data, *311 Service Requests from 2010 to Present*, exported for requests created August 1–31, 2026. The export includes closings up to September 3, 2026.
- **Loaded** into SQLite with [`load_311.py`](https://github.com/muhammadn63/TalkToData/blob/main/load_311.py) from my TalkToData project. It converts dates and computes `hours_to_close`. That value is left empty for the 49,085 requests that were still open, and for 341 where the closed date was before the created date (a data-entry problem).
- **Population** for per-resident rates comes from the 2020 Census.

## Findings

### 1. The Bronx has the highest complaint rate, driven by housing

![Housing complaints per 10,000 residents by borough](charts/1_housing_per_capita.png)

Brooklyn files the most requests overall (103,741), but it is also the largest borough. Per resident, the **Bronx** leads with 436 requests per 10,000 residents, compared with 265 to 379 elsewhere. The gap comes from housing (HPD) complaints: 117 per 10,000 in the Bronx, against 33 in Queens and 21 in Staten Island. The Bronx also has the highest noise rate (127 per 10,000). Queens and Brooklyn lead on parking complaints instead (95 and 90 per 10,000).

### 2. Response times range from an hour to a week, depending on the agency

![Median days to close by agency](charts/2_days_to_close_by_agency.png)

The NYPD, which handles 46% of all requests (mostly illegal parking, blocked driveways and noise), closes them in a median of **1.4 hours**. The Department of Housing Preservation and Development (HPD) takes a median of **7.1 days**.

Medians only count requests that were closed, so they flatter agencies with a backlog. Among requests created August 1–15, which had at least two and a half weeks to close:

| Agency | Median days to close | Still open at export |
|---|---|---|
| HPD (housing) | 7.1 | 25.6% |
| DOHMH (health) | 3.7 | 44.5% |
| DPR (parks) | 1.9 | 55.4% |
| DOT (transportation) | 1.7 | 13.1% |
| DSNY (sanitation) | 1.6 | 4.1% |
| NYPD | 0.1 | 0.0% |

Parks looks fast by its median, yet more than half of its early-August requests were still open.

### 3. Within housing, heat is handled fast and other conditions wait

![HPD median days to close by complaint type](charts/3_hpd_days_by_type.png)

Heat and hot water complaints close in a median of **1.9 days**. Every other common housing problem takes **5.9 to 9.4 days**, including unsanitary conditions (14,558 requests, the most common housing complaint), water leaks and broken doors or windows. Heat is also the one housing type that rarely stays open: 6% of early-August heat requests were still open, against 20–30% for the others. The data does not say why. A likely reason is that heat and hot water have legal response requirements, and that appears to drive faster triage.

### 4. Noise complaints peak late at night and on weekends

![Noise complaints by hour](charts/4_noise_by_hour.png)

Noise accounts for 21% of all requests (70,404). The peak hour is 10pm, and **47%** arrive between 9pm and 2am. August 2026 has five Saturdays, Sundays and Mondays but four of every other weekday, so I compared averages per day: a weekend day averaged **3,604** noise complaints, a weekday **1,637** (2.2 times as many on weekends). Friday is in between (2,066 per day).

## Recommendations

1. **Give non-heat housing complaints a response target, starting in the Bronx.** Heat shows HPD can close complaints in about 2 days. Unsanitary conditions, leaks and door/window problems take 6–9 days, and a quarter stay open for weeks. A published target and a weekly backlog report for these types, piloted in the Bronx where volume per resident is highest, would show whether faster triage is possible.
2. **Report backlog alongside speed.** Median time-to-close hides open requests (55% of early-August Parks requests were still open). Agency dashboards should show "% still open after 14 days" next to median days.
3. **Staff noise response for weekend nights.** Nearly half of noise complaints come in between 9pm and 2am, and weekends double the volume. Response capacity should follow that pattern instead of being spread evenly.
4. **Target parking enforcement in Queens and Brooklyn,** which file about 2.4 to 2.5 times as many parking and blocked-driveway complaints per resident as Manhattan (90–95 vs. 38 per 10,000).

## Limitations

- **One month.** August has no heating season and more outdoor noise, so seasonal patterns (heat complaints peak in winter) are not represented.
- **"Closed" is not "fixed".** A request can be closed with "no violation found" or "unable to access". This analysis measures closing time, not whether the problem was solved.
- **Complaints measure reporting, not conditions.** Higher rates can reflect more willingness to call 311, not only more problems.
- **Snapshot.** Open rates depend on the export date (September 3), which is why backlog is measured only on requests from August 1–15.

## Reproduce it

```bash
pip install -r requirements.txt
python analysis.py path/to/nyc311.db
```

To build `nyc311.db`, run `load_311.py` from [TalkToData](https://github.com/muhammadn63/TalkToData) on the NYC Open Data CSV export, or use the slim copy in that repo at `demo_data/nyc311.db`. The script prints every number in this README and saves the charts to `charts/`.
