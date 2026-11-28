# NJ Transit / PATH 延误 + 新泽西天气：数据源说明

更新：2026-11-25（项目内部笔记）

## 已下载到本文件夹的数据

| 文件夹 / 文件 | 内容 | 时间范围 | 粒度 |
|---|---|---|---|
| `njt_official/` (42 个 csv) | NJ Transit 官方准点率（On-Time Performance, OTP）和取消车次原因，分线路（NEC 东北走廊线、NJCL 北泽西海岸线、RARV、MNE、MNBN、BNTN、PASC、ACRL），另有轻轨、公交 | 2017-04 到 2026（最新月） | **按月** |
| `weather/noaa_lcd_EWR_hourly_2018_2026.csv` | NOAA LCD（Local Climatological Data，本地气候数据），纽瓦克机场 EWR 站，已清洗成每小时一行：气温、露点、湿度、降水、能见度、风速、阵风、气压、是否下雪/下雨/雾/雷暴 | 2018-01-01 到 2026-11-14 | 每小时，77,473 行，公制单位，时间为当地标准时间 LST（不随夏令时变） |
| `weather/noaa_ghcnd_EWR_daily_2017_2026.csv` | NOAA GHCN-Daily 日数据，EWR 站：最高/最低温（°F）、降水（in）、降雪、积雪、平均风速、最大阵风、天气标记（WT01 雾、WT03 雷、WT08 霾） | 2017-01-01 到 2026-11-15 | 每天 |
| `path/ridepath_sample_*.json` | PATH 实时到站接口的一份样本 | 2026-11-25 | 实时 |
| `path/path_collector.py` | PATH 实时数据采集脚本（每分钟抓一次存 csv） | 从运行那天开始 | 每分钟 |

## NJ Transit 逐车次延误数据（最关键，需从 Kaggle 下载）

- Kaggle：NJ Transit + Amtrak (NEC) Rail Performance，作者 Pranav Badami
  搜 "pranavbadami nj transit amtrak nec performance"
  https://www.kaggle.com/datasets/pranavbadami/nj-transit-amtrak-nec-performance
- 内容：每趟车每一站的计划时间、实际时间、延误分钟数（delay_minutes）、线路、站名、状态
- 范围：2018-03 到 2020-05，按月一个 csv，几百万行
- 需要免费 Kaggle 账号登录才能下载。下载后用 merged/merge.py 合并。

## PATH 延误数据的现实情况

- PATH 没有公开的历史逐车次延误数据。Port Authority 只公布月度客流（PATH Monthly Ridership Report, PDF）。
- 可用的方法：
  1. 实时接口 `https://www.panynj.gov/bin/portauthority/ridepath.json`（不需要 key），用 `path_collector.py` 自己采几周，把"预计到站时间"和 GTFS 时刻表对比算延误。
  2. PATH GTFS 时刻表：https://www.panynj.gov/path/download-schedules.html
  3. 开源工具：https://github.com/mrazza/path-data 、 https://github.com/jamespfennell/path-train-gtfs-realtime
- 建议：PATH 作为补充（自采 2 到 3 周的数据做个小对比），主模型用 NJ Transit。

## 其他可选来源

- NJ Transit 开发者平台（GTFS 时刻表 + GTFS-RT 实时）：https://developer.njtransit.com ，需要注册拿 token，只能从现在往后采。
- NJ Transit 官方准点率下载页：https://www.njtransit.com/performance-data-download
- Open-Meteo 历史天气 API（免费、无需 key，可按任意经纬度拿逐小时数据，适合每个车站各取一份天气）：https://open-meteo.com/en/docs/historical-weather-api 。

## 怎么合并（join）

- NJ Transit 逐车次（Kaggle） + 小时天气：用 `scheduled_time` 向下取整到小时，对上 `datetime_LST`。
  注意 LCD 是标准时间（EST，不调夏令时），夏令时期间要把列车时间减 1 小时再对。
- 空间上：新泽西北部车站基本都在 EWR 附近 30 km 内，统一用 EWR 一个站即可；想更细可以用 Open-Meteo 按车站经纬度取天气。
- 月度官方数据 + 日天气：按年月汇总（雪天数、总降水、极端高温天数）后对 OTP 百分比，只有约 100 行，适合做描述性分析，不适合当主分类数据。

## 重叠时间段

- **逐车次分析：2018-03 到 2020-05**（Kaggle NJT × NOAA 小时/日天气），这是主数据集。
- 月度分析：2017-04 到 2026-10（NJT 官方月度 × NOAA 日天气）。
- PATH：只有从开始采集那天往后。

## 建议的分类目标

- 主目标：`delayed = 1 if delay_minutes > 5 else 0`（NJ Transit 官方准点定义是晚点不超过 5 分 59 秒，所以用 >5 分钟和官方口径一致）。
- 特征：小时气温、降水量、是否下雪、积雪深度、能见度、阵风、是否雷暴；再加上 线路、站点、小时、星期几、是否高峰、站序（离起点第几站）。
- 备选目标：某天某线路取消率是否高于均值（用官方月度/日数据）；或三分类 准点 / 小延误（5 到 15 分钟）/ 大延误（>15 分钟）。
- 晚点样本应该是少数（具体比例下载后算），类别不平衡，评估用 F1、召回率、AUC，不要只看准确率。

## 合并后的数据（merged/，2026-11-25 生成）

来源：Kaggle NJ Transit 逐车次数据（上传的 archive (1).zip，2018-03 到 2020-05）× EWR 天气。
只保留 NJ Transit 车次、状态为 departed（实际到站，去掉 estimated 和 cancelled）。

- `njt_weather_stop_level.csv.gz`：每趟车每一站一行，516.9 万行。`delayed` = 该站延误 > 5 分钟（占 26.7%）。
- `njt_weather_trip_level.csv`：每趟车一行，43.8 万行，**建议用这个做分类**。
  - 标签 `delayed` = 终点站延误 > 5 分钟（占 34.4%，和官方 OTP 按终点算的口径一致）
  - 列车特征：line、origin、destination、n_stops、hour、weekday、month、peak（工作日 6 到 9 点、16 到 19 点）
  - 小时天气（w_ 开头，出发那一小时）：w_temp_C、w_precip_mm、w_visibility_km、w_wind_ms、w_gust_ms、w_snow、w_rain、w_fog、w_thunder 等
  - 日天气（d_ 开头）：d_prcp_in、d_snow_in、d_snowdepth_in、d_tmax_F、d_tmin_F、d_gust_mph
  - 不要把 final_delay_min、max_delay_min 当特征，它们就是标签本身（会数据泄漏）
- 初步观察：出发时正在下雪的车次晚点率 41.5%，不下雪时 34.3%；Atlantic City Line、Montclair-Boonton 晚点率最高。
- 时间对齐：列车时间（含夏令时）转成东部标准时间（EST）后取整到小时，再对 LCD 的 datetime_LST；天气缺失率 0.01%。
