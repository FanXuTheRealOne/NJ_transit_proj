# 每 60 秒抓一次 PATH 实时到站数据，追加到 path_realtime.csv
# 运行: python path_collector.py   (建议放在一直开着的电脑或免费云主机上跑几周)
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
