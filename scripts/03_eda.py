"""
03_eda.py
---------
Exploratory analysis of the cleaned clickstream: traffic, conversion, value,
devices, categories, sources, time-of-day and order-value distributions.

Outputs -> outputs/plots/01..08_*.png and outputs/tables/*.csv

Run:  python scripts/03_eda.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
PLOTS = ROOT / "outputs" / "plots"
TABLES = ROOT / "outputs" / "tables"

NAVY = "#1B4965"
ORANGE = "#E76F51"
TEAL = "#2A9D8F"
GOLD = "#E9C46A"
SKY = "#8ECAE6"
RED = "#D62828"
GREY = "#6C757D"

sns.set_theme(style="whitegrid")
plt.rcParams.update({
    "figure.dpi": 150,
    "font.size": 10,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
})


def save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(PLOTS / name, bbox_inches="tight")
    plt.close(fig)
    print("saved", name)


def pct(series: pd.Series) -> pd.Series:
    return (series * 100).round(2)


def main() -> None:
    PLOTS.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)

    s = pd.read_csv(PROC / "sessions_clean.csv", parse_dates=["session_start"])
    s["hour"] = s["session_start"].dt.hour
    print(f"Sessions: {len(s):,} | Orders: {int(s['is_converted'].sum()):,}")

    # ---- monthly trend ------------------------------------------------------
    monthly = s.groupby("month").agg(
        sessions=("session_id", "count"),
        carts=("max_step", lambda x: int((x >= 2).sum())),
        checkouts=("max_step", lambda x: int((x >= 3).sum())),
        orders=("is_converted", "sum"),
        revenue=("order_value", "sum"),
        mobile_share=("device_type", lambda x: (x == "Mobile").mean() * 100),
    ).reset_index()
    monthly["conversion_pct"] = pct(monthly["orders"] / monthly["sessions"])
    monthly["cart_abandonment_pct"] = pct(1 - monthly["orders"] / monthly["carts"].replace(0, np.nan))
    monthly["aov_inr"] = (monthly["revenue"] / monthly["orders"].replace(0, np.nan)).round(2)
    monthly["revenue"] = monthly["revenue"].round(2)
    monthly["mobile_share"] = monthly["mobile_share"].round(1)
    monthly.to_csv(TABLES / "monthly_trend.csv", index=False)

    fig, ax1 = plt.subplots(figsize=(11, 5))
    ax1.bar(monthly["month"], monthly["sessions"] / 1000, color=SKY, label="Sessions (000s)")
    ax1.set_ylabel("Sessions (thousands)")
    ax1.set_xlabel("")
    ax1.tick_params(axis="x", rotation=45)
    ax2 = ax1.twinx()
    ax2.plot(monthly["month"], monthly["conversion_pct"], color=ORANGE, marker="o", lw=2.5, label="Conversion %")
    ax2.set_ylabel("Conversion (%)")
    ax2.set_ylim(0, max(monthly["conversion_pct"]) * 1.35)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=False)
    ax1.set_title("Festive traffic surges, but conversion does not keep pace")
    save(fig, "01_monthly_traffic_conversion.png")

    # ---- device summary -----------------------------------------------------
    dev = s.groupby("device_type").agg(
        sessions=("session_id", "count"),
        orders=("is_converted", "sum"),
        revenue=("order_value", "sum"),
        revenue_at_risk=("revenue_at_risk", "sum"),
        carts=("max_step", lambda x: int((x >= 2).sum())),
    ).reset_index()
    dev["conversion_pct"] = pct(dev["orders"] / dev["sessions"])
    dev["cart_abandonment_pct"] = pct(1 - dev["orders"] / dev["carts"].replace(0, np.nan))
    dev["session_share_pct"] = pct(dev["sessions"] / dev["sessions"].sum())
    dev["aov_inr"] = (dev["revenue"] / dev["orders"].replace(0, np.nan)).round(2)
    dev = dev.sort_values("sessions", ascending=False)
    dev.to_csv(TABLES / "segment_summary.csv", index=False)

    fig, ax1 = plt.subplots(figsize=(8.5, 5))
    bars = ax1.bar(dev["device_type"], dev["session_share_pct"], color=[NAVY, TEAL, GOLD, GREY][:len(dev)])
    for b, v in zip(bars, dev["session_share_pct"]):
        ax1.text(b.get_x() + b.get_width() / 2, v + .8, f"{v:.1f}%", ha="center", fontsize=10)
    ax1.set_ylabel("Share of sessions (%)")
    ax1.set_ylim(0, max(dev["session_share_pct"]) * 1.25)
    ax2 = ax1.twinx()
    ax2.plot(dev["device_type"], dev["conversion_pct"], color=ORANGE, marker="o", lw=2.5)
    for x, y in zip(range(len(dev)), dev["conversion_pct"]):
        ax2.annotate(f"{y:.2f}%", (x, y), textcoords="offset points", xytext=(0, 10),
                     ha="center", color=ORANGE, fontweight="bold")
    ax2.set_ylabel("Conversion (%)")
    ax2.set_ylim(0, max(dev["conversion_pct"]) * 1.5)
    ax1.set_title("Mobile drives traffic; desktop drives conversion")
    save(fig, "02_device_traffic_conversion.png")

    # ---- category summary ---------------------------------------------------
    cat = s.groupby("primary_category").agg(
        sessions=("session_id", "count"),
        orders=("is_converted", "sum"),
        revenue=("order_value", "sum"),
        revenue_at_risk=("revenue_at_risk", "sum"),
        avg_cart_value=("cart_value", "mean"),
        mobile_share=("device_type", lambda x: (x == "Mobile").mean() * 100),
    ).reset_index()
    cat["conversion_pct"] = pct(cat["orders"] / cat["sessions"])
    cat["aov_inr"] = (cat["revenue"] / cat["orders"].replace(0, np.nan)).round(2)
    cat["session_share_pct"] = pct(cat["sessions"] / cat["sessions"].sum())
    cat = cat.sort_values("conversion_pct")
    cat.to_csv(TABLES / "category_summary.csv", index=False)

    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    bars = ax.barh(cat["primary_category"], cat["conversion_pct"], color=ORANGE)
    for b, v, n in zip(bars, cat["conversion_pct"], cat["sessions"]):
        ax.text(v + .05, b.get_y() + b.get_height() / 2, f"{v:.2f}%  ({n / 1000:.1f}k sessions)",
                va="center", fontsize=9)
    ax.set_xlabel("Session conversion (%)")
    ax.set_ylabel("")
    ax.set_xlim(0, max(cat["conversion_pct"]) * 1.45)
    ax.set_title("Electronics is the weakest converting category")
    save(fig, "03_category_conversion.png")

    # ---- traffic source -----------------------------------------------------
    src = s.groupby("traffic_source").agg(
        sessions=("session_id", "count"),
        orders=("is_converted", "sum"),
        revenue=("order_value", "sum"),
        carts=("max_step", lambda x: int((x >= 2).sum())),
    ).reset_index()
    src["conversion_pct"] = pct(src["orders"] / src["sessions"])
    src["cart_abandonment_pct"] = pct(1 - src["orders"] / src["carts"].replace(0, np.nan))
    src["aov_inr"] = (src["revenue"] / src["orders"].replace(0, np.nan)).round(2)
    src = src.sort_values("conversion_pct", ascending=False)
    src.to_csv(TABLES / "source_summary.csv", index=False)

    fig, ax = plt.subplots(figsize=(9.5, 5))
    bars = ax.bar(src["traffic_source"], src["conversion_pct"], color=TEAL)
    for b, v, n in zip(bars, src["conversion_pct"], src["sessions"]):
        ax.text(b.get_x() + b.get_width() / 2, v + .06, f"{v:.2f}%", ha="center", fontsize=10)
        ax.text(b.get_x() + b.get_width() / 2, v / 2, f"{n / 1000:.0f}k", ha="center",
                fontsize=8, color="white", fontweight="bold")
    ax.set_ylabel("Conversion (%)")
    ax.set_xlabel("")
    ax.tick_params(axis="x", rotation=15)
    ax.set_ylim(0, max(src["conversion_pct"]) * 1.22)
    ax.set_title("Email and direct traffic convert best; social is high-volume, low-intent")
    save(fig, "04_source_conversion.png")

    # ---- hourly traffic -----------------------------------------------------
    hourly = s.groupby("hour").agg(
        sessions=("session_id", "count"),
        orders=("is_converted", "sum"),
        mobile_share=("device_type", lambda x: (x == "Mobile").mean() * 100),
    ).reset_index()
    hourly["conversion_pct"] = pct(hourly["orders"] / hourly["sessions"])
    hourly["mobile_share"] = hourly["mobile_share"].round(1)
    hourly.to_csv(TABLES / "hourly_traffic.csv", index=False)

    fig, ax1 = plt.subplots(figsize=(10.5, 5))
    ax1.bar(hourly["hour"], hourly["sessions"] / 1000, color=SKY)
    ax1.set_xlabel("Hour of day (24h)")
    ax1.set_ylabel("Sessions (thousands)")
    ax1.set_xticks(range(0, 24, 2))
    ax2 = ax1.twinx()
    ax2.plot(hourly["hour"], hourly["conversion_pct"], color=ORANGE, marker="o", lw=2.3)
    ax2.set_ylabel("Conversion (%)")
    ax2.set_ylim(0, max(hourly["conversion_pct"]) * 1.45)
    ax1.set_title("The 8-10 pm traffic peak is not the conversion peak")
    save(fig, "05_hourly_traffic_conversion.png")

    # ---- day of week --------------------------------------------------------
    dow = s.groupby(["day_of_week", "day_name"]).agg(
        sessions=("session_id", "count"), orders=("is_converted", "sum"),
    ).reset_index().sort_values("day_of_week")
    dow["conversion_pct"] = pct(dow["orders"] / dow["sessions"])
    dow.to_csv(TABLES / "day_of_week.csv", index=False)
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    bars = ax.bar(dow["day_name"], dow["conversion_pct"], color=NAVY)
    for b, v in zip(bars, dow["conversion_pct"]):
        ax.text(b.get_x() + b.get_width() / 2, v + .03, f"{v:.2f}%", ha="center", fontsize=9)
    ax.set_ylabel("Conversion (%)")
    ax.set_xlabel("")
    ax.set_ylim(0, max(dow["conversion_pct"]) * 1.2)
    ax.set_title("Weekend browsing does not translate into weekend buying")
    save(fig, "06_day_of_week_conversion.png")

    # ---- order value distribution ------------------------------------------
    sold = s[s["is_converted"] == 1]["order_value"].clip(upper=s["order_value"].quantile(.99))
    fig, ax = plt.subplots(figsize=(9, 4.8))
    sns.histplot(sold, bins=45, color=TEAL, ax=ax, edgecolor="white")
    ax.axvline(sold.median(), color=ORANGE, ls="--", lw=2,
               label=f"Median INR {sold.median():,.0f}")
    ax.set_xlabel("Order value (INR, 99th percentile capped)")
    ax.set_ylabel("Orders")
    ax.legend(frameon=False)
    ax.set_title("Most orders sit between INR 1,000 and INR 3,500")
    save(fig, "07_order_value_distribution.png")

    # ---- order value by category -------------------------------------------
    cat_order = s[s["is_converted"] == 1].copy()
    order_cat = (cat_order.groupby("primary_category")["order_value"]
                 .agg(["median", "mean", "count"]).reset_index()
                 .sort_values("median"))
    order_cat.to_csv(TABLES / "order_value_by_category.csv", index=False)
    fig, ax = plt.subplots(figsize=(9.5, 5))
    sns.barplot(data=order_cat, x="median", y="primary_category", hue="primary_category",
                palette="crest", ax=ax, legend=False)
    for i, (m, n) in enumerate(zip(order_cat["median"], order_cat["count"])):
        ax.text(m + 20, i, f"INR {m:,.0f}  (n={n:,})", va="center", fontsize=9)
    ax.set_xlabel("Median order value (INR)")
    ax.set_ylabel("")
    ax.set_xlim(0, order_cat["median"].max() * 1.4)
    ax.set_title("Electronics carries the highest basket value")
    save(fig, "08_order_value_by_category.png")

    # ---- console recap ------------------------------------------------------
    print("\n-- headline EDA --")
    print(f"Mobile share       : {(s['device_type'] == 'Mobile').mean() * 100:.1f}%")
    print(f"Mobile conversion  : {s.loc[s['device_type'] == 'Mobile', 'is_converted'].mean() * 100:.2f}%")
    print(f"Desktop conversion : {s.loc[s['device_type'] == 'Desktop', 'is_converted'].mean() * 100:.2f}%")
    print(f"Best category      : {cat.iloc[-1]['primary_category']} ({cat.iloc[-1]['conversion_pct']:.2f}%)")
    print(f"Worst category     : {cat.iloc[0]['primary_category']} ({cat.iloc[0]['conversion_pct']:.2f}%)")
    print(f"Evening traffic    : {(s['time_of_day'] == 'Evening (17-20)').mean() * 100:.1f}% of sessions")


if __name__ == "__main__":
    main()
