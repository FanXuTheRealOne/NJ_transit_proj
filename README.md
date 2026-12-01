# Does Weather Make NJ Transit Trains Late?

A data mining class project (Course 513, final project). We took two years of real New Jersey Transit train records, matched every train with the weather at Newark Airport, and asked a simple question:

> **If you know the weather, can you tell which trains will be late?**

Short answer: **weather matters, but a lot less than you'd think.** Heavy rain, freezing cold and summer heat all make delays more likely, but whether *your* train is late depends much more on which line it's on, what time it leaves and how long the trip is.

---

## What we predicted

For each train run, we predict `delayed = 1` if it reached its **last stop more than 5 minutes late**. That's NJ Transit's own definition of "on time" (within 5:59), so our label means "late by the railroad's own standard". About **34%** of trains in the data are late.

We only use things you'd know **before the train leaves**:

| Group | Features |
|---|---|
| The train | line, heading into or out of NYC/Hoboken, number of stops, scheduled trip length |
| The clock | hour of departure, weekday, weekend, rush hour |
| The weather (Newark Airport) | temperature, rain/snow/fog/thunder, precipitation this hour and over the last 3 hours, snow in the last 6 hours, visibility, wind and gusts, daily rain/snowfall/snow on the ground |

## The data

| Source | What it has | Link |
|---|---|---|
| Kaggle, *NJ Transit + Amtrak (NEC) Rail Performance* by Pranav Badami | scheduled vs actual time at every stop, Mar 2018 – May 2020 | [kaggle.com](https://www.kaggle.com/datasets/pranavbadami/nj-transit-amtrak-nec-performance) |
| NOAA Local Climatological Data, Newark Airport | hourly weather | [ncei.noaa.gov](https://www.ncei.noaa.gov/products/land-based-station/local-climatological-data) |
| NOAA GHCN-Daily, Newark Airport | daily rain, snowfall, snow depth | [ncei.noaa.gov](https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily) |
| NJ Transit monthly on-time stats | monthly on-time % and cancellation reasons by line (background only) | [njtransit.com](https://www.njtransit.com/performance-data-download) |

After cleaning we have **438,218 train runs** on 11 lines. The weather files are small and included in this repo. The train data is too big for GitHub (about 100 MB after merging), so you download it from Kaggle and rebuild it with one command (see *How to run*).

One small trap worth knowing about: NOAA reports time in local *standard* time all year, while train schedules follow daylight saving time. We shift train times to standard time before matching them to the weather hour.

## How we did it

1. **Look at the data first.** Delay rates by line, by hour, by month, and under different weather.
2. **Build features.** Only pre-departure information. We dropped anything that leaks the answer (the actual delay minutes), the train ID, and the month (more on that below).
3. **Split by time, not at random.** Train on Mar 2018 – May 2019, tune on Jun – Aug 2019, test once on Sep 2019 – Feb 2020. The COVID months (Mar – May 2020) are left out because nothing about them was normal.
4. **Train 10 models.** Logistic regression and "always on time" as baselines; KNN, Naive Bayes, CART, a C5.0-style tree (plus a boosted version), random forest and a small neural network from class; XGBoost and LightGBM on top.
5. **Deal with the imbalance.** Since only a third of trains are late, we compare class weights, SMOTE and simply moving the decision threshold.
6. **Explain the result.** Feature importance, an ablation (same model with and without weather), and SHAP to see which way each weather variable pushes the prediction.

### Why the split matters so much

This turned out to be the most interesting lesson of the project.

If you shuffle all trains and split at random, adding weather seems to help (AUC goes from 0.783 to 0.793). But that's an illusion. Trains on the same day share the same bad luck: one broken signal at Newark can delay dozens of them. Daily weather numbers are basically a fingerprint for the date, so the model learns "*this* day was bad" rather than "rain is bad". Once you test on **future months the model has never seen**, the weather gain disappears.

The same thing happened with `month`. November and December 2018 were terrible (over half of all trains late, during the rush to install Positive Train Control), so a model with `month` learns "November = late", which isn't true the next year. We left it out.

## What we found

### Weather does make a difference, a modest one

| Condition | Share of trains late |
|---|---|
| Dry (no rain in last 3 h) | 34% |
| 2–10 mm of rain in last 3 h | 40% |
| More than 10 mm in last 3 h | 46% |
| Below 0 °C | 38% |
| 10–20 °C | 33% |
| Above 30 °C | 39% |

Temperature is U-shaped: frozen switches in winter, overheated wires and rails in summer, mild days are best.

One surprise: with more than 4 inches of snow on the ground, only 26% of trains are late. That's **not** because snow helps. The data only includes trains that actually ran, and in big storms NJ Transit cancels trains or runs a reduced schedule, so the trains that would have been very late simply aren't in the data.

### Model comparison (test set: Sep 2019 – Feb 2020)

| Model | AUC | Accuracy | Recall (late trains caught) | F1 |
|---|---|---|---|---|
| **LightGBM** | **0.750** | **0.675** | 0.687 | 0.613 |
| XGBoost | 0.741 | 0.650 | 0.737 | 0.612 |
| Random forest | 0.737 | 0.635 | 0.788 | 0.618 |
| C5.0-style tree | 0.735 | 0.649 | 0.732 | 0.610 |
| CART | 0.733 | 0.647 | 0.725 | 0.606 |
| Neural network (MLP) | 0.710 | 0.617 | 0.755 | 0.597 |
| KNN (k = 51) | 0.668 | 0.597 | 0.683 | 0.559 |
| C5.0-style, boosted | 0.636 | 0.552 | 0.750 | 0.556 |
| Logistic regression | 0.612 | 0.560 | 0.639 | 0.522 |
| Naive Bayes | 0.603 | 0.522 | 0.758 | 0.543 |
| Always say "on time" | 0.500 | 0.625 | 0 | 0 |

How to read this:

- **AUC** asks: if you pick one late train and one on-time train, how often does the model give the late one a higher risk? 0.5 is a coin flip, 1.0 is perfect.
- **Accuracy alone is misleading here.** A "model" that always says "on time" gets 62.5% accuracy and never catches a single late train.
- Tree-based models win because delays depend on *combinations* (this line, at this hour, on a weekend), which trees pick up naturally and linear models don't.

### So how much does weather help?

We trained the same LightGBM model four ways:

| Features | Test AUC |
|---|---|
| Schedule + line only | 0.756 |
| + weather | 0.742 |
| + weather, with "more rain can only make it worse" rules | 0.750 |
| Weather only | 0.497 |

- **Weather on its own can't rank trains at all** (0.497 is a coin flip). That makes sense: every train leaving Newark in the same hour sees the same weather.
- **Adding weather doesn't improve ranking on future data.** Without guardrails it actually overfits a bit. We added monotone constraints (more rain, snow or wind can only raise the risk, never lower it) to stop the model from learning odd patterns tied to particular days, and that recovers most of the loss.
- But the model **does learn the right direction**: with weather, trains in bad weather get a higher average risk than trains in dry weather, which matches what really happened (40% vs 37% late in the test period).
- SHAP puts about **87%** of the explanation on schedule and line, and **13%** on weather.

**Bottom line:** weather raises the delay level of a whole hour or day by a few percentage points. Which specific train ends up late is mostly about the line, the time and the trip length, plus random incidents that no weather station can see.

## Limitations

- Cancelled trains aren't in the data, which hides the worst storm days.
- One weather station (Newark Airport) for the whole network.
- No incident data (signal failures, problems in the Hudson River tunnels), which are major real causes of delay.
- The test winter (2019–20) had very little snow, so snow effects are hard to check on new data.

## What's next

- **PATH trains.** PATH doesn't publish historical delay data. `path/path_collector.py` polls the Port Authority's public real-time feed once a minute. After a few weeks of collecting, those arrival predictions can be compared with the published schedule to measure PATH delays and run the same analysis.
- Weather per station instead of one airport (e.g. the Open-Meteo historical API).
- A day-level question ("will more than X% of trains on this line be late today?"), where weather should matter more.

## How to run

```bash
pip install -r requirements.txt

# 1. Download the Kaggle dataset (free account needed) and save the zip, e.g. as archive.zip
#    https://www.kaggle.com/datasets/pranavbadami/nj-transit-amtrak-nec-performance

# 2. Rebuild the merged train + weather table (a few minutes, ~100 MB output)
python merged/merge.py archive.zip \
    weather/noaa_lcd_EWR_hourly_2018_2026.csv \
    weather/noaa_ghcnd_EWR_daily_2017_2026.csv \
    merged

# 3. Open and run the notebook top to bottom (about 4 minutes on a laptop)
jupyter notebook Final_Project_NJT_Weather.ipynb
```

Don't want to run anything? `Final_Project_NJT_Weather.html` is the notebook with all outputs and charts, viewable in any browser, `Final_Project_Report.docx` is the written report, and `Final_Presentation.pptx` (or the `.pdf`) is the deck we present in class (speaker notes are in the pptx).

Everything uses `random_state = 42`, so you should get the same numbers.

## What's in this repo

```
Final_Project_NJT_Weather.ipynb   main notebook: EDA, models, comparison, SHAP
Final_Project_NJT_Weather.html    same notebook, rendered with all outputs
Final_Project_Report.docx         written report + slide outline + references
Final_Presentation.pptx           final presentation slides (with speaker notes), PDF copy next to it
merged/merge.py                   builds the train-run table from Kaggle + NOAA data
weather/                          NOAA hourly and daily weather at Newark Airport
njt_official/                     NJ Transit monthly on-time and cancellation stats
path/                             PATH real-time collector script and a sample response
docs/data_sources.md              notes on every data source and how they were joined
```

## References

1. Badami, P. *NJ Transit + Amtrak (NEC) Rail Performance*. Kaggle.
2. NOAA NCEI. *Local Climatological Data* and *GHCN-Daily*, Newark Liberty International Airport.
3. NJ Transit. *Performance Data Download*.
4. Pedregosa et al. (2011). Scikit-learn: Machine Learning in Python. *JMLR* 12.
5. Chen & Guestrin (2016). XGBoost: A Scalable Tree Boosting System. *KDD*.
6. Ke et al. (2017). LightGBM: A Highly Efficient Gradient Boosting Decision Tree. *NeurIPS*.
7. Lundberg & Lee (2017). A Unified Approach to Interpreting Model Predictions. *NeurIPS*.
8. Chawla et al. (2002). SMOTE: Synthetic Minority Over-sampling Technique. *JAIR* 16.
9. Quinlan (1993). *C4.5: Programs for Machine Learning*.
10. Breiman (2001). Random Forests. *Machine Learning* 45.
