"""Step 1 analysis: Nigeria port concentration 2019-2025.
Source: IMF PortWatch monthly aggregate pinned locally, see data/README.md
(Sources: Kpler; UN Global Platform; IMF PortWatch). Derived results only.
"""
import os
import pathlib
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = pathlib.Path(os.environ.get("PORTWATCH_CSV", ROOT / "data" / "nigeria_portwatch_monthly.csv"))
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
RESULTS.mkdir(parents=True, exist_ok=True)
FIGURES.mkdir(parents=True, exist_ok=True)
if not SRC.exists():
    sys.exit(f"Source data not found: {SRC}. See data/README.md for how to obtain it, "
             "or set PORTWATCH_CSV to your local copy.")

df = pd.read_csv(SRC)
df = df[df.year.between(2019, 2025)].copy()
assert len(df) == 29 * 84, len(df)  # 29 ports x 84 months

def yearly(d):
    rows = []
    for y, g in d.groupby("year"):
        by = g.groupby("port_name").portcalls.sum().sort_values(ascending=False)
        total = by.sum(); shares = by / total
        ent = -(shares[shares > 0] * np.log(shares[shares > 0])).sum() / np.log(len(shares))
        rows.append(dict(year=int(y), total_calls=int(total),
            lagos_calls=int(by.get("Lagos", 0)), lagos_share_pct=round(by.get("Lagos",0)/total*100,1),
            lekki_calls=int(by.get("Lekki", 0)),
            lagos_lekki_share_pct=round((by.get("Lagos",0)+by.get("Lekki",0))/total*100,1),
            top3_share_pct=round(shares.head(3).sum()*100,1),
            hhi=int(round((shares**2).sum()*10000)), entropy_norm=round(float(ent),3),
            tanker_share_pct=round(g.portcalls_tanker.sum()/g.portcalls.sum()*100,1),
            container_share_pct=round(g.portcalls_container.sum()/g.portcalls.sum()*100,1)))
    return pd.DataFrame(rows)

all_ports = yearly(df)
named = yearly(df[~df.port_name.str.contains("Offshore Oil Terminal")])
all_ports.to_csv(RESULTS/"table1_yearly_all_ports.csv", index=False)
named.to_csv(RESULTS/"table1b_yearly_named_ports_only.csv", index=False)

by = df.groupby(["year","port_name"]).portcalls.sum().unstack(fill_value=0)
chg = (by.loc[2025]-by.loc[2019]).sort_values(ascending=False)
decomp = pd.DataFrame({"port": chg.index, "calls_2019": by.loc[2019, chg.index].astype(int),
                       "calls_2025": by.loc[2025, chg.index].astype(int), "change": chg.astype(int)})
decomp.to_csv(RESULTS/"table2_decomposition_2019_2025.csv", index=False)

cols = dict(Container="portcalls_container", **{"Dry bulk":"portcalls_dry_bulk"},
            **{"General cargo":"portcalls_general_cargo"}, **{"Ro-ro":"portcalls_roro"}, Tanker="portcalls_tanker")
mix = pd.DataFrame({k: df.groupby("year")[v].sum() for k,v in cols.items()}).loc[[2019,2025]].astype(int)
mix.loc["change"] = mix.loc[2025]-mix.loc[2019]
mix.to_csv(RESULTS/"table3_vessel_mix.csv")

# Monthly Lagos-share trend (descriptive OLS; inference to be finalised with HAC SEs)
m = df.groupby("year_month").apply(lambda g: pd.Series({
    "total": g.portcalls.sum(),
    "lagos_share": g.loc[g.port_name=="Lagos","portcalls"].sum()/g.portcalls.sum()*100})).reset_index()
m["t"] = np.arange(len(m))
slope, intercept = np.polyfit(m.t, m.lagos_share, 1)
print(f"Monthly Lagos share trend: {slope*12:.2f} percentage points per year (descriptive)")
print(all_ports.to_string(index=False))
print(decomp.head(8).to_string(index=False)); print(mix)

plt.rcParams.update({"font.size":10, "axes.spines.top":False, "axes.spines.right":False})
# Fig1 concentration
fig, ax = plt.subplots(figsize=(9,4.8))
ax.bar(all_ports.year, all_ports.total_calls, alpha=.15, width=.62, label="Total calls (bars, left axis)")
ax2 = ax.twinx()
ax2.plot(all_ports.year, all_ports.lagos_share_pct, marker="o", lw=2.5, label="Lagos share %")
ax2.plot(all_ports.year, all_ports.lagos_lekki_share_pct, marker="s", lw=2.5, label="Lagos+Lekki share %")
ax2.plot(all_ports.year, all_ports.tanker_share_pct, marker="^", lw=2.5, label="Tanker share %")
ax.set_xlabel("Year"); ax.set_ylabel("Total recorded calls"); ax2.set_ylabel("% of recorded calls")
ax.set_xticks(all_ports.year); ax.grid(axis="y", alpha=.25)
h1,l1 = ax.get_legend_handles_labels(); h2,l2 = ax2.get_legend_handles_labels()
ax.legend(h1+h2, l1+l2, frameon=False, loc="lower left", fontsize=8.5)
plt.title("Nigeria's ports got busier, but Lagos' slice got smaller", loc="left", weight="bold")
plt.tight_layout(); plt.savefig(FIGURES/"fig1_concentration.png", dpi=220); plt.close()

# Fig2 decomposition waterfall-style bars (top movers)
top = pd.concat([decomp.head(6), decomp.tail(5)])
fig, ax = plt.subplots(figsize=(9,5.2))
colors = ["#1b7f5a" if v>0 else "#b03a2e" for v in top.change]
ax.barh(top.port[::-1], top.change[::-1], color=colors[::-1])
for i,v in enumerate(top.change[::-1]): ax.text(v+(8 if v>0 else -8), i, f"{v:+d}", va="center", ha="left" if v>0 else "right", fontsize=9)
ax.axvline(0,color="black",lw=.8); ax.set_xlim(-330,300); ax.set_xlabel("Change in recorded calls, 2019 to 2025")
ax.grid(axis="x", alpha=.25)
plt.title("Who took Lagos' share? Biggest gainers and losers, 2019-2025", loc="left", weight="bold")
plt.tight_layout(); plt.savefig(FIGURES/"fig2_decomposition.png", dpi=220); plt.close()

# Fig3 vessel mix change
fig, ax = plt.subplots(figsize=(9,4.6))
vals = mix.loc["change"]; colors = ["#1b7f5a" if v>0 else "#b03a2e" for v in vals]
ax.bar(vals.index, vals.values, color=colors)
for i,v in enumerate(vals.values): ax.text(i, v+(10 if v>0 else -18), f"{v:+d}", ha="center", fontsize=9)
ax.axhline(0,color="black",lw=.8); ax.set_ylabel("Change in calls, 2019 to 2025"); ax.grid(axis="y",alpha=.25)
plt.title("Fewer tankers, more cargo ships: the mix is changing", loc="left", weight="bold")
plt.tight_layout(); plt.savefig(FIGURES/"fig3_vessel_mix.png", dpi=220); plt.close()
print("saved to", RESULTS, "and", FIGURES)
