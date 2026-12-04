# Pulse Atlas

A Streamlit dashboard for India's digital payments, built on PhonePe Pulse open data
(2018 Q1 to 2026 Q3, 36 states and UTs, 780+ districts), plus the earlier Pulse export
(handset brands and payment value by type, 2018 to 2022).

## Run it
```bash
pip install -r requirements.txt
streamlit run app.py
```

## What's inside
- Atlas: state map (filled regions, bubbles, or both), rankings, engagement bubble chart, auto-written read-out
- Trends: compound growth, animated state race, YoY/QoQ growth bars and heatmap, payment-category mix, animated time-lapse map
- State deep-dive: district rankings, treemap, district trends, indexed state-vs-state comparison
- Devices and payments: leading handset brand by state, brand share over time, biggest gainers and losers, payment value by type
- Explorer: sortable table, CSV downloads, methodology
- 12 sidebar dropdowns: metric, payment category, year, quarter, time basis, growth basis,
  focus state, compare state, map style, colour palette, ranking size, ranking order

## Refresh the data
```bash
git clone --depth 1 https://github.com/PhonePe/pulse.git
python build_data.py pulse/data
```
This rewrites the three CSVs in `data/`. For the Drive export, run `python build_drive.py <folder with aggregated_transaction.csv and aggregated_user.csv>`. The state map in `assets/` is bundled.

## Deploy
Push this folder to GitHub and deploy on Streamlit Community Cloud with `app.py` as the entry point.
