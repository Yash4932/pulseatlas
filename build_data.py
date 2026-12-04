"""Builds compact CSVs from a clone of github.com/PhonePe/pulse.
Usage: python build_data.py /path/to/pulse/data
"""
import json, os, sys, glob
import pandas as pd

SRC = sys.argv[1] if len(sys.argv) > 1 else "../pulse/data"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(OUT, exist_ok=True)

def load(p):
    with open(p) as f:
        return json.load(f)["data"]

def periods(base):
    for yd in sorted(glob.glob(os.path.join(base, "[0-9]*"))):
        for q in sorted(glob.glob(os.path.join(yd, "*.json"))):
            yield int(os.path.basename(yd)), int(os.path.basename(q)[0]), q

# ---------- State level (from country hover maps) ----------
rows = {}
def put(key, **kw):
    rows.setdefault(key, {}).update(kw)

b = f"{SRC}/map/transaction/hover/country/india"
for y, q, p in periods(b):
    for r in load(p)["hoverDataList"]:
        m = r["metric"][0]
        put((r["name"], y, q), txn_count=m["count"], txn_amount=m["amount"])
for kind, col in (("user", "users"), ("merchant", "merchants")):
    b = f"{SRC}/map/{kind}/hover/country/india"
    for y, q, p in periods(b):
        for name, v in load(p)["hoverData"].items():
            put((name, y, q), **{col: v["registeredCount"]})
st = pd.DataFrame([{"state": k[0], "year": k[1], "quarter": k[2], **v} for k, v in rows.items()])
st.to_csv(f"{OUT}/state_quarterly.csv", index=False)

# ---------- District level ----------
rows = {}
states = sorted(os.listdir(f"{SRC}/map/transaction/hover/country/india/state"))
for s in states:
    sname = s.replace("-", " ")
    b = f"{SRC}/map/transaction/hover/country/india/state/{s}"
    for y, q, p in periods(b):
        for r in load(p)["hoverDataList"]:
            m = r["metric"][0]
            put((sname, r["name"], y, q), txn_count=m["count"], txn_amount=m["amount"])
    for kind, col in (("user", "users"), ("merchant", "merchants")):
        b = f"{SRC}/map/{kind}/hover/country/india/state/{s}"
        if not os.path.isdir(b):
            continue
        for y, q, p in periods(b):
            for name, v in load(p)["hoverData"].items():
                put((sname, name, y, q), **{col: v["registeredCount"]})
di = pd.DataFrame([{"state": k[0], "district": k[1], "year": k[2], "quarter": k[3], **v} for k, v in rows.items()])
di.to_csv(f"{OUT}/district_quarterly.csv", index=False)

# ---------- Payment categories ----------
rows = []
b = f"{SRC}/aggregated/transaction/country/india"
for y, q, p in periods(b):
    for c in load(p)["transactionData"]:
        rows.append(("India", y, q, c["name"], c["paymentInstruments"][0]["count"]))
for s in states:
    b = f"{SRC}/aggregated/transaction/country/india/state/{s}"
    for y, q, p in periods(b):
        for c in load(p)["transactionData"]:
            rows.append((s.replace("-", " "), y, q, c["name"], c["paymentInstruments"][0]["count"]))
pd.DataFrame(rows, columns=["state", "year", "quarter", "category", "count"]).to_csv(f"{OUT}/category_quarterly.csv", index=False)
print("done", len(st), len(di), len(rows))
