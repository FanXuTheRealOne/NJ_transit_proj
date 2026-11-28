# Polls the PATH real-time arrivals feed every 60 seconds and appends rows to path_realtime.csv
# Run: python path_collector.py   (leave it running for a few weeks on an always-on machine or a small cloud VM)
import requests, csv, time, os, datetime
URL = "https://www.panynj.gov/bin/portauthority/ridepath.json"
OUT = "path_realtime.csv"
new = not os.path.exists(OUT)
while True:
    try:
        js = requests.get(URL, timeout=20).json()
        now = datetime.datetime.now().isoformat(timespec="seconds")
        with open(OUT, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["poll_time","station","direction","target","headsign","line_color","seconds_to_arrival","last_updated"]); new = False
            for st in js["results"]:
                for d in st["destinations"]:
                    for m in d["messages"]:
                        w.writerow([now, st["consideredStation"], d["label"], m["target"], m["headSign"],
                                    m["lineColor"], m["secondsToArrival"], m["lastUpdated"]])
    except Exception as e:
        print("error", e)
    time.sleep(60)
