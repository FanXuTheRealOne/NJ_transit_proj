import pandas as pd, numpy as np, zipfile, sys
ZIP, WH, WD, OUT = sys.argv[1:5]
z = zipfile.ZipFile(ZIP)
months = sorted(n for n in z.namelist() if n[:2] == "20")
inv = pd.concat([pd.read_csv(z.open(n), dtype=str) for n in z.namelist() if n.startswith("invalid")])
parts = []
for n in months:
    d = pd.read_csv(z.open(n), dtype={"train_id": str})
    d = d[(d.type == "NJ Transit") & (d.status == "departed") & d.scheduled_time.notna()]
    parts.append(d.drop(columns=["type", "status"]))
    print(n, len(d), flush=True)
s = pd.concat(parts, ignore_index=True)
s["scheduled_time"] = pd.to_datetime(s.scheduled_time)
s["date"] = pd.to_datetime(s.date)
s["stop_sequence"] = s.stop_sequence.astype(int)
s = s.drop_duplicates(["date", "train_id", "stop_sequence"])
# weather: LCD is local standard time (EST, no DST) -> convert train local time to EST
loc = s.scheduled_time.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
s["hour_LST"] = loc.dt.tz_convert("Etc/GMT+5").dt.tz_localize(None).dt.floor("h")
wh = pd.read_csv(WH, parse_dates=["datetime_LST"]).drop(columns=["weather_codes"]).add_prefix("w_")
s = s.merge(wh, left_on="hour_LST", right_on="w_datetime_LST", how="left").drop(columns=["w_datetime_LST"])
wd = pd.read_csv(WD, parse_dates=["DATE"])[["DATE", "PRCP", "SNOW", "SNWD", "TMAX", "TMIN", "AWND", "WSF2"]]
wd.columns = ["date", "d_prcp_in", "d_snow_in", "d_snowdepth_in", "d_tmax_F", "d_tmin_F", "d_wind_mph", "d_gust_mph"]
s = s.merge(wd, on="date", how="left")
s["hour"] = s.scheduled_time.dt.hour
s["weekday"] = s.scheduled_time.dt.dayofweek
s["delayed"] = (s.delay_minutes > 5).astype(int)
s.to_csv(OUT + "/njt_weather_stop_level.csv.gz", index=False, float_format="%.3f")
# trip level: one row per train run, label from last stop (how NJT measures OTP)
s = s.sort_values(["date", "train_id", "stop_sequence"])
g = s.groupby(["date", "train_id"])
first, last = g.first(), g.last()
t = pd.DataFrame({
    "line": first.line, "origin": first["from"], "destination": last["to"],
    "sched_depart": first.scheduled_time, "sched_arrive": last.scheduled_time,
    "n_stops": g.size(), "final_delay_min": last.delay_minutes, "max_delay_min": g.delay_minutes.max(),
})
t["hour"] = t.sched_depart.dt.hour; t["weekday"] = t.sched_depart.dt.dayofweek
t["month"] = t.sched_depart.dt.month
t["peak"] = ((t.weekday < 5) & (t.hour.between(6, 9) | t.hour.between(16, 19))).astype(int)
wcols = [c for c in s.columns if c.startswith("w_") or c.startswith("d_")]
t = t.join(first[wcols])
t["delayed"] = (t.final_delay_min > 5).astype(int)
t = t.reset_index()
t.to_csv(OUT + "/njt_weather_trip_level.csv", index=False, float_format="%.3f")
print("stop rows", len(s), "trip rows", len(t))
print("stop delayed rate", s.delayed.mean(), "trip delayed rate", t.delayed.mean())
print("weather missing (stop)", s.w_temp_C.isna().mean())
print(t.groupby(t.w_snow)["delayed"].mean()); print(t.groupby(pd.cut(t.d_snow_in,[-1,0,1,4,30]))["delayed"].agg(["mean","size"]))
print(t.groupby("line").delayed.mean().sort_values())
print("invalid trains listed", len(inv))
