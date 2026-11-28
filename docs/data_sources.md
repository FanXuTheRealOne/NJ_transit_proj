# Data sources

Notes on every dataset used in this project, where it comes from, and how the pieces fit together.

## Included in this repo

| Folder / file | What it is | Period | Granularity |
|---|---|---|---|
| `njt_official/` (42 CSVs) | NJ Transit's official on-time performance (OTP) and cancellation reasons, per rail line (NEC, NJCL, RARV, MNE, MNBN, BNTN, PASC, ACRL), plus light rail and bus | Apr 2017 – 2026 | monthly |
| `weather/noaa_lcd_EWR_hourly_2018_2026.csv` | NOAA Local Climatological Data for Newark Airport (EWR), cleaned to one row per hour: temperature, dew point, humidity, precipitation, visibility, wind, gust, pressure, and snow / rain / fog / thunder flags | Jan 2018 – Nov 2026 | hourly (77,473 rows), metric units, local *standard* time (no daylight saving) |
| `weather/noaa_ghcnd_EWR_daily_2017_2026.csv` | NOAA GHCN-Daily for EWR: max/min temperature (°F), precipitation (in), snowfall, snow depth, average wind, peak gust, weather-type flags (WT01 fog, WT03 thunder, WT08 haze) | Jan 2017 – Nov 2026 | daily |
| `path/ridepath_sample_*.json` | one sample response from the PATH real-time arrivals feed | Nov 2026 | real time |
| `path/path_collector.py` | script that polls that feed once a minute and saves it to CSV | from the day you start it | per minute |

## Not included (too large): train-by-train delays

- **Kaggle: NJ Transit + Amtrak (NEC) Rail Performance**, by Pranav Badami
  https://www.kaggle.com/datasets/pranavbadami/nj-transit-amtrak-nec-performance
- Scheduled and actual time, delay in minutes, line, station and status for every stop of every train.
- March 2018 – May 2020, one CSV per month, millions of rows.
- Needs a free Kaggle account. After downloading, build the modeling table with `merged/merge.py` (see the main README).

`merge.py` produces two files in `merged/`:

- `njt_weather_stop_level.csv.gz`: one row per train per stop (5.17M rows); `delayed` = more than 5 min late at that stop (26.7%).
- `njt_weather_trip_level.csv`: one row per train run (438,218 rows). **This is the table the notebook uses.**
  - Label `delayed` = more than 5 min late at the final stop (34.4%), which matches how NJ Transit measures on-time performance.
  - Train features: line, origin, destination, number of stops, hour, weekday, month, peak (weekdays 6–9 am and 4–7 pm).
  - Hourly weather at the departure hour (`w_` prefix) and daily weather (`d_` prefix).
  - `final_delay_min` and `max_delay_min` are the answer itself and must never be used as features.
- Only NJ Transit trains with status "departed" are kept (estimated and cancelled rows are dropped).

## How the tables are joined

- **Time:** NOAA LCD uses local standard time all year. Train times follow daylight saving time, so they are converted to Eastern Standard Time, rounded down to the hour, and matched to the LCD hour. Daily weather is matched by date. Less than 0.01% of trains end up without weather.
- **Space:** most northern New Jersey stations are within about 30 km of Newark Airport, so a single station (EWR) is used for the whole network. Per-station weather (e.g. from the Open-Meteo historical API, https://open-meteo.com/en/docs/historical-weather-api) would be a natural improvement.
- **Overlap:** train-level analysis covers March 2018 – May 2020. The monthly official data overlaps with daily weather from April 2017 to 2026, but at roughly 100 rows it is only good for description, not for training a classifier.

## PATH

- PATH does not publish historical train-level delay data. The Port Authority only publishes monthly ridership reports.
- Ways to get PATH delays going forward:
  1. Real-time feed `https://www.panynj.gov/bin/portauthority/ridepath.json` (no key needed): run `path_collector.py` for a few weeks and compare predicted arrivals against the GTFS schedule.
  2. PATH GTFS schedules: https://www.panynj.gov/path/download-schedules.html
  3. Open-source tools: https://github.com/mrazza/path-data and https://github.com/jamespfennell/path-train-gtfs-realtime

## Other sources

- NJ Transit developer portal (GTFS schedules and GTFS-RT real time): https://developer.njtransit.com (registration required, only collects from now on).
- NJ Transit official performance downloads: https://www.njtransit.com/performance-data-download
