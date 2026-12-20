"""Step 2a: uncertainty and sensitivity checks for Nigeria port concentration.
Monthly IMF PortWatch-derived panel, complete years 2019-2025 only.
OLS with Newey-West (HAC) standard errors implemented directly (no statsmodels).
"""
import os
import pathlib
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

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
assert len(df) == 29 * 84

def monthly_share(frame, numerator_ports):
    rows = []
    for ym, g in frame.groupby("year_month"):
        total = g.portcalls.sum()
        num = g.loc[g.port_name.isin(numerator_ports), "portcalls"].sum()
        rows.append(dict(year_month=ym, year=int(ym[:4]), month=int(ym[5:7]),
                         total=total, numerator=num, share_pct=100 * num / total))
    m = pd.DataFrame(rows).sort_values("year_month").reset_index(drop=True)
    m["t_years"] = np.arange(len(m)) / 12.0
    return m

def ols_hac(y, X, lag=6):
    y = np.asarray(y, float); X = np.asarray(X, float)
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    resid = y - X @ beta
    n, k = X.shape
    meat = X.T @ np.diag(resid**2) @ X
    for L in range(1, lag + 1):
        w = 1 - L / (lag + 1)
        s = (X[L:] * resid[L:, None]).T @ (X[:-L] * resid[:-L, None])
        meat += w * (s + s.T)
    cov = XtX_inv @ meat @ XtX_inv
    cov *= n / (n - k)  # small-sample adjustment
    se = np.sqrt(np.diag(cov))
    tcrit = stats.t.ppf(0.975, n - k)
    p = 2 * stats.t.sf(np.abs(beta / se), n - k)
    return beta, se, beta - tcrit * se, beta + tcrit * se, p, resid

def trend_model(m, label, mask=None, seasonal=True):
    d = m if mask is None else m[mask].copy()
    cols = [np.ones(len(d)), d.t_years.values]
    if seasonal:
        for mo in range(2, 13):
            cols.append((d.month.values == mo).astype(float))
    X = np.column_stack(cols)
    beta, se, lo, hi, p, _ = ols_hac(d.share_pct.values, X, lag=6)
    return dict(check=label, months=len(d), trend_pp_per_year=round(beta[1], 3),
                hac_se=round(se[1], 3), ci95_low=round(lo[1], 3),
                ci95_high=round(hi[1], 3), p_value=float(p[1]))

all_df = df
named_df = df[~df.port_name.str.contains("Offshore Oil Terminal")]
no_ot4_df = df[df.port_name != "Nigeria - Offshore Oil Terminal 4"]

lagos = monthly_share(all_df, ["Lagos"])
lagos_lekki = monthly_share(all_df, ["Lagos", "Lekki"])
lagos_named = monthly_share(named_df, ["Lagos"])
lagos_no_ot4 = monthly_share(no_ot4_df, ["Lagos"])
tanker_rows = []
for ym, g in df.groupby("year_month"):
    tanker_rows.append(dict(year_month=ym, year=int(ym[:4]), month=int(ym[5:7]),
                            share_pct=100 * g.portcalls_tanker.sum() / g.portcalls.sum()))
tanker = pd.DataFrame(tanker_rows); tanker["t_years"] = np.arange(len(tanker)) / 12

checks = [
    trend_model(lagos, "Lagos share, all 29 ports/terminals (main)"),
    trend_model(lagos_lekki, "Lagos+Lekki share, all ports/terminals"),
    trend_model(lagos_named, "Lagos share, named ports only (offshore terminals excluded)"),
    trend_model(lagos_no_ot4, "Lagos share, Offshore Oil Terminal 4 excluded only"),
    trend_model(lagos, "Lagos share, COVID years 2020-2021 excluded",
                mask=~lagos.year.isin([2020, 2021])),
    trend_model(lagos, "Lagos share, no seasonal adjustment", seasonal=False),
    trend_model(tanker, "Tanker share, all ports/terminals"),
]
checks_df = pd.DataFrame(checks)
checks_df.to_csv(RESULTS / "table4_uncertainty_checks.csv", index=False)

# Two-year endpoint averages: less hostage to one unusual year
def endpoint(m, label):
    early = 100 * m[m.year.isin([2019, 2020])].numerator.sum() / m[m.year.isin([2019, 2020])].total.sum()
    late = 100 * m[m.year.isin([2024, 2025])].numerator.sum() / m[m.year.isin([2024, 2025])].total.sum()
    return dict(series=label, share_2019_2020_pct=round(early, 2),
                share_2024_2025_pct=round(late, 2), change_pp=round(late - early, 2))
endpoints = pd.DataFrame([
    endpoint(lagos, "Lagos"), endpoint(lagos_lekki, "Lagos+Lekki"),
    endpoint(lagos_named, "Lagos, named ports only")])
endpoints.to_csv(RESULTS / "table5_two_year_endpoints.csv", index=False)

# Lekki timing check: level + slope change from Apr 2023 (association, not proof of cause)
m = lagos.copy()
m["post_lekki"] = (m.year_month >= "2023-04").astype(float)
t0 = m.loc[m.year_month == "2023-04", "t_years"].iloc[0]
m["post_trend"] = np.maximum(0, m.t_years - t0)
cols = [np.ones(len(m)), m.t_years.values, m.post_lekki.values, m.post_trend.values]
cols += [(m.month.values == mo).astype(float) for mo in range(2, 13)]
beta, se, lo, hi, p, _ = ols_hac(m.share_pct.values, np.column_stack(cols), lag=6)
lekki_check = pd.DataFrame([
    dict(term="Lagos trend before Apr 2023 (pp/year)", estimate=round(beta[1],3),
         ci95_low=round(lo[1],3), ci95_high=round(hi[1],3), p_value=float(p[1])),
    dict(term="Level change from Apr 2023 (pp)", estimate=round(beta[2],3),
         ci95_low=round(lo[2],3), ci95_high=round(hi[2],3), p_value=float(p[2])),
    dict(term="Extra slope after Apr 2023 (pp/year)", estimate=round(beta[3],3),
         ci95_low=round(lo[3],3), ci95_high=round(hi[3],3), p_value=float(p[3])),
])
lekki_check.to_csv(RESULTS / "table6_lekki_timing_check.csv", index=False)

# Figure: monthly shares + sensitivity forest
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), gridspec_kw={"width_ratios": [1.35, 1]})
x = pd.to_datetime(lagos.year_month)
axes[0].plot(x, lagos.share_pct, lw=1.2, alpha=.55, label="Lagos, monthly")
axes[0].plot(x, lagos.share_pct.rolling(12, center=True).mean(), lw=2.6, label="Lagos, 12-month average")
axes[0].plot(x, lagos_lekki.share_pct.rolling(12, center=True).mean(), lw=2.6, label="Lagos+Lekki, 12-month average")
axes[0].axvline(pd.Timestamp("2023-04-01"), color="grey", ls="--", lw=1)
axes[0].text(pd.Timestamp("2023-05-01"), axes[0].get_ylim()[1]-1, "Lekki commercial\noperations", fontsize=8, va="top")
axes[0].set_ylabel("% of recorded calls"); axes[0].grid(axis="y", alpha=.25)
axes[0].legend(frameon=False, fontsize=8.5, loc="lower left")
axes[0].set_title("The fall is not one strange month", loc="left", weight="bold")

forest = checks_df.iloc[:6].iloc[::-1]
ypos = np.arange(len(forest))
axes[1].errorbar(forest.trend_pp_per_year, ypos,
                 xerr=[forest.trend_pp_per_year-forest.ci95_low,
                       forest.ci95_high-forest.trend_pp_per_year],
                 fmt="o", capsize=4)
axes[1].axvline(0, color="black", lw=.8)
axes[1].set_yticks(ypos)
axes[1].set_yticklabels([s.replace(", ", ",\n", 1) for s in forest.check], fontsize=7.5)
axes[1].set_xlabel("Trend, percentage points per year (95% CI)")
axes[1].grid(axis="x", alpha=.25)
axes[1].set_title("Every check still points down", loc="left", weight="bold")
plt.tight_layout(); plt.savefig(FIGURES / "fig4_uncertainty_checks.png", dpi=220); plt.close()

print(checks_df.to_string(index=False))
print(endpoints.to_string(index=False))
print(lekki_check.to_string(index=False))
print("saved to", RESULTS, "and", FIGURES)
