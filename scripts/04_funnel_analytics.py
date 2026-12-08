"""
04_funnel_analytics.py
----------------------
The analytical core of the project: where the checkout leaks, how the leak
differs by device/category/time, why shoppers leave, how much revenue is at
risk, which fix to ship first, and how to test it.

Outputs -> outputs/tables/*.csv and outputs/plots/09..19_*.png

Run:  python scripts/04_funnel_analytics.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import Rectangle
from scipy.stats import norm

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

STEP_LABELS = [
    "Session start", "Product view", "Add to cart", "Checkout started",
    "Shipping details completed", "Payment details completed", "Order placed",
]
DROP_STAGE = [None, "Before product view", "Product page", "Cart",
              "Shipping / address form", "Payment method", "Payment authorization"]
STAGE_ORDER = ["Before product view", "Product page", "Cart",
               "Shipping / address form", "Payment method", "Payment authorization"]
DEVICE_ORDER = ["Mobile", "Desktop", "Tablet"]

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


def pct(x):
    return round(float(x) * 100, 2)


def reason_reach(ab: pd.DataFrame, stage: str, reason: str) -> int:
    sub = ab[ab["abandon_stage"] == stage]
    specified = sub[sub["abandon_reason"] != "not_specified"]
    if len(specified) == 0:
        return 0
    share = (specified["abandon_reason"] == reason).mean()
    return int(round(len(sub) * share))


def top_reason(sub: pd.DataFrame) -> str:
    vc = sub.loc[sub["abandon_reason"] != "not_specified", "abandon_reason"].value_counts()
    return vc.index[0] if len(vc) else "not_specified"


def sample_size(p1: float, p2: float, alpha: float = .05, power: float = .80) -> int:
    z_a = norm.ppf(1 - alpha / 2)
    z_b = norm.ppf(power)
    p_bar = (p1 + p2) / 2
    n = ((z_a * np.sqrt(2 * p_bar * (1 - p_bar))
          + z_b * np.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2) / ((p2 - p1) ** 2)
    return int(np.ceil(n))


def main() -> None:
    PLOTS.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)

    s = pd.read_csv(PROC / "sessions_clean.csv", parse_dates=["session_start"])
    ab = s[s["is_converted"] == 0].copy()
    total = len(s)
    orders = int(s["is_converted"].sum())
    aov = s.loc[s["is_converted"] == 1, "order_value"].mean()

    # =====================================================================
    # 1. Overall funnel + KPI snapshot
    # =====================================================================
    counts = np.array([int((s["max_step"] >= i).sum()) for i in range(7)])
    funnel = pd.DataFrame({
        "step_order": range(7),
        "step_name": STEP_LABELS,
        "sessions_reached": counts,
        "pct_of_total_sessions": (counts / total * 100).round(2),
        "pct_of_previous_step": [100.0] + [round(counts[i] / counts[i - 1] * 100, 2) for i in range(1, 7)],
        "drop_off_sessions": [0] + [int(counts[i - 1] - counts[i]) for i in range(1, 7)],
        "drop_off_stage": DROP_STAGE,
        "drop_off_pct_of_previous": [0.0] + [round((1 - counts[i] / counts[i - 1]) * 100, 2) for i in range(1, 7)],
        "is_checkout_step": [0, 0, 0, 1, 1, 1, 1],
    })
    total_drop = counts[0] - counts[-1]
    funnel["share_of_total_dropoff_pct"] = (funnel["drop_off_sessions"] / total_drop * 100).round(2)
    funnel.to_csv(TABLES / "funnel_overall.csv", index=False)

    checkout = funnel[funnel["step_order"] >= 4]
    top_checkout = checkout.sort_values("drop_off_pct_of_previous", ascending=False).iloc[0]
    shipping_stage = s[s["abandon_stage"] == "Shipping / address form"]
    payment_stage = s[s["abandon_stage"].isin(["Payment method", "Payment authorization"])]
    cart_stage = s[s["abandon_stage"] == "Cart"]

    cart_abandonment = (1 - orders / max(int((s["max_step"] >= 2).sum()), 1)) * 100
    checkout_completion = orders / max(int((s["max_step"] >= 3).sum()), 1) * 100
    abandoned_value = s["revenue_at_risk"].sum()
    mobile = s[s["device_type"] == "Mobile"]
    desktop = s[s["device_type"] == "Desktop"]
    mobile_conv = mobile["is_converted"].mean() * 100
    desktop_conv = desktop["is_converted"].mean() * 100
    payment_reached = s[s["max_step"] >= 5]
    payment_failures = int((s["max_step"] == 5).sum())
    return_rate = (s["order_status"].isin(["Returned", "Cancelled"]).sum()
                   / max(orders, 1) * 100)

    kpis = [
        ("total_sessions", total, "count"),
        ("unique_visitors", int(s["visitor_id"].nunique()), "count"),
        ("product_view_sessions", int((s["max_step"] >= 1).sum()), "count"),
        ("cart_sessions", int((s["max_step"] >= 2).sum()), "count"),
        ("checkout_starts", int((s["max_step"] >= 3).sum()), "count"),
        ("shipping_completed", int((s["max_step"] >= 4).sum()), "count"),
        ("payment_completed", int((s["max_step"] >= 5).sum()), "count"),
        ("orders", orders, "count"),
        ("overall_conversion_pct", round(orders / total * 100, 2), "%"),
        ("cart_abandonment_rate_pct", round(cart_abandonment, 2), "%"),
        ("checkout_completion_pct", round(checkout_completion, 2), "%"),
        ("avg_order_value_inr", round(aov, 2), "INR"),
        ("gross_revenue_inr", round(s["order_value"].sum(), 2), "INR"),
        ("net_revenue_inr", round(s["revenue_realized"].sum(), 2), "INR"),
        ("abandoned_cart_value_inr", round(abandoned_value, 2), "INR"),
        ("recoverable_revenue_inr", round(abandoned_value * .15, 2), "INR (15% recovery assumption)"),
        ("mobile_session_share_pct", round((s["device_type"] == "Mobile").mean() * 100, 2), "%"),
        ("mobile_conversion_pct", round(mobile_conv, 2), "%"),
        ("desktop_conversion_pct", round(desktop_conv, 2), "%"),
        ("mobile_desktop_conversion_gap_pp", round(desktop_conv - mobile_conv, 2), "pp"),
        ("returning_visitor_share_pct", round((s["is_new_visitor"] == 0).mean() * 100, 2), "%"),
        ("avg_cart_value_inr", round(s.loc[s["max_step"] >= 2, "cart_value"].mean(), 2), "INR"),
        ("avg_session_duration_sec", round(s["duration_sec"].mean(), 1), "seconds"),
        ("payment_failure_rate_pct", round(payment_failures / max(len(payment_reached), 1) * 100, 2), "%"),
        ("return_cancel_rate_pct", round(return_rate, 2), "%"),
        ("biggest_checkout_drop_stage", top_checkout["drop_off_stage"], "stage"),
        ("biggest_checkout_drop_pct", float(top_checkout["drop_off_pct_of_previous"]), "%"),
    ]
    pd.DataFrame(kpis, columns=["metric", "value", "unit"]).to_csv(TABLES / "kpi_snapshot.csv", index=False)

    # =====================================================================
    # 2. Funnel by device / category / time-of-day / source
    # =====================================================================
    def funnel_rows(df: pd.DataFrame, group_col: str, group_values: list[str]) -> pd.DataFrame:
        rows = []
        for g in group_values:
            sub = df[df[group_col] == g]
            if len(sub) == 0:
                continue
            c = np.array([int((sub["max_step"] >= i).sum()) for i in range(7)])
            for i in range(7):
                prev = c[i - 1] if i > 0 else c[0]
                rows.append({
                    group_col: g,
                    "group_sessions": len(sub),
                    "step_order": i,
                    "step_name": STEP_LABELS[i],
                    "sessions_reached": int(c[i]),
                    "pct_of_group_sessions": round(c[i] / c[0] * 100, 2),
                    "pct_of_previous_step": 100.0 if i == 0 else round(c[i] / prev * 100, 2),
                    "drop_off_pct_of_previous": 0.0 if i == 0 else round((1 - c[i] / prev) * 100, 2),
                })
        return pd.DataFrame(rows)

    dev_funnel = funnel_rows(s, "device_type", ["Mobile", "Desktop", "Tablet", "Unknown"])
    dev_funnel.to_csv(TABLES / "funnel_by_device.csv", index=False)

    cat_funnel = funnel_rows(s, "primary_category",
                             ["Fashion", "Electronics", "Beauty", "Home & Kitchen", "Sports", "Grocery"])
    cat_funnel.to_csv(TABLES / "funnel_by_category.csv", index=False)

    tod_funnel = funnel_rows(s, "time_of_day",
                             ["Night (00-05)", "Morning (06-11)", "Afternoon (12-16)",
                              "Evening (17-20)", "Late evening (21-23)"])
    tod_funnel.to_csv(TABLES / "funnel_by_time_of_day.csv", index=False)

    src_funnel = funnel_rows(s, "traffic_source",
                             ["Organic Search", "Paid Search", "Social", "Email", "Direct", "Affiliate"])
    src_funnel.to_csv(TABLES / "funnel_by_source.csv", index=False)

    # =====================================================================
    # 3. Step x device drop-off matrix
    # =====================================================================
    transitions = [
        (1, "Product view", "Before product view"),
        (2, "Add to cart", "Product page"),
        (3, "Checkout started", "Cart"),
        (4, "Shipping details completed", "Shipping / address form"),
        (5, "Payment details completed", "Payment method"),
        (6, "Order placed", "Payment authorization"),
    ]
    matrix_rows = []
    for step, label, stage in transitions:
        row = {"step_order": step, "step_name": label, "drop_off_stage": stage}
        for d in DEVICE_ORDER:
            sub = s[s["device_type"] == d]
            n_prev = int((sub["max_step"] >= step - 1).sum())
            n_cur = int((sub["max_step"] >= step).sum())
            row[f"{d.lower()}_dropoff_pct"] = round((1 - n_cur / max(n_prev, 1)) * 100, 2)
        row["mobile_gap_pp"] = round(row["mobile_dropoff_pct"] - row["desktop_dropoff_pct"], 2)
        matrix_rows.append(row)
    matrix = pd.DataFrame(matrix_rows)
    matrix.to_csv(TABLES / "dropoff_matrix_step_device.csv", index=False)

    # =====================================================================
    # 4. Abandon reasons
    # =====================================================================
    reason_counts = (
        ab.groupby(["abandon_stage", "abandon_reason"], as_index=False)
        .size().rename(columns={"size": "responses"})
    )
    stage_totals = ab.groupby("abandon_stage").size().rename("all_abandoners")
    reason_counts = reason_counts.merge(stage_totals, on="abandon_stage", how="left")
    specified_totals = (
        ab[ab["abandon_reason"] != "not_specified"]
        .groupby("abandon_stage").size().rename("specified_responses")
    )
    reason_counts = reason_counts.merge(specified_totals, on="abandon_stage", how="left")
    reason_counts["response_rate_pct"] = (
        reason_counts["specified_responses"] / reason_counts["all_abandoners"] * 100
    ).round(2)
    reason_counts["share_of_step_responses_pct"] = np.where(
        reason_counts["abandon_reason"] == "not_specified", 0.0,
        (reason_counts["responses"] / reason_counts["specified_responses"] * 100).round(2),
    )
    reason_counts["stage_order"] = reason_counts["abandon_stage"].map(
        {s: i for i, s in enumerate(STAGE_ORDER)}
    )
    reason_counts = reason_counts.sort_values(
        ["stage_order", "responses"], ascending=[True, False]
    ).drop(columns="stage_order")
    reason_counts.to_csv(TABLES / "abandon_reasons.csv", index=False)

    reason_dev = (
        ab[ab["device_type"].isin(DEVICE_ORDER) & (ab["abandon_reason"] != "not_specified")]
        .groupby(["abandon_stage", "device_type", "abandon_reason"], as_index=False)
        .size().rename(columns={"size": "responses"})
    )
    dev_tot = (
        ab[ab["device_type"].isin(DEVICE_ORDER) & (ab["abandon_reason"] != "not_specified")]
        .groupby(["abandon_stage", "device_type"]).size().rename("specified_responses")
    )
    reason_dev = reason_dev.merge(dev_tot, on=["abandon_stage", "device_type"], how="left")
    reason_dev["share_pct"] = (reason_dev["responses"] / reason_dev["specified_responses"] * 100).round(2)
    reason_dev.to_csv(TABLES / "abandon_reasons_by_device.csv", index=False)

    # =====================================================================
    # 5. Lost revenue by stage
    # =====================================================================
    risk = (
        s[s["revenue_at_risk"] > 0]
        .groupby("abandon_stage")
        .agg(abandoned_sessions=("session_id", "count"),
             abandoned_cart_value_inr=("revenue_at_risk", "sum"),
             avg_cart_value_inr=("revenue_at_risk", "mean"),
             mobile_share_pct=("device_type", lambda x: (x == "Mobile").mean() * 100))
        .reset_index()
    )
    risk["abandoned_cart_value_inr"] = risk["abandoned_cart_value_inr"].round(2)
    risk["avg_cart_value_inr"] = risk["avg_cart_value_inr"].round(2)
    risk["mobile_share_pct"] = risk["mobile_share_pct"].round(1)
    risk["share_of_revenue_at_risk_pct"] = (
        risk["abandoned_cart_value_inr"] / risk["abandoned_cart_value_inr"].sum() * 100
    ).round(2)
    top_reasons = []
    for stage in risk["abandon_stage"]:
        top_reasons.append(top_reason(ab[ab["abandon_stage"] == stage]))
    risk["top_reason"] = top_reasons
    risk["stage_order"] = risk["abandon_stage"].map({s: i for i, s in enumerate(STAGE_ORDER)})
    risk = risk.sort_values("abandoned_cart_value_inr", ascending=False).drop(columns="stage_order")
    risk.to_csv(TABLES / "lost_revenue_by_step.csv", index=False)

    # =====================================================================
    # 6. Payment performance
    # =====================================================================
    pay = s[s["max_step"] >= 5].copy()
    perf = (
        pay.groupby("payment_method")
        .agg(payment_sessions=("session_id", "count"),
             orders=("is_converted", "sum"),
             revenue_inr=("order_value", "sum"),
             avg_attempts=("payment_attempts", "mean"))
        .reset_index()
    )
    perf["success_rate_pct"] = (perf["orders"] / perf["payment_sessions"] * 100).round(2)
    perf["failed_sessions"] = perf["payment_sessions"] - perf["orders"]
    perf["failure_rate_pct"] = (perf["failed_sessions"] / perf["payment_sessions"] * 100).round(2)
    perf["avg_attempts"] = perf["avg_attempts"].round(2)
    perf["revenue_inr"] = perf["revenue_inr"].round(2)
    fail = pay[pay["max_step"] == 5]
    fail_top = (
        fail.groupby(["payment_method", "payment_error"]).size()
        .reset_index(name="n").sort_values("n", ascending=False)
        .drop_duplicates("payment_method").set_index("payment_method")["payment_error"]
    )
    perf["top_failure_reason"] = perf["payment_method"].map(fail_top).fillna("none")
    perf = perf.sort_values("payment_sessions", ascending=False)
    perf.to_csv(TABLES / "payment_performance.csv", index=False)

    # =====================================================================
    # 7. Category x device gap
    # =====================================================================
    gap_rows = []
    for cat in ["Fashion", "Electronics", "Beauty", "Home & Kitchen", "Sports", "Grocery"]:
        row = {"primary_category": cat}
        for d in ["Mobile", "Desktop"]:
            sub = s[(s["primary_category"] == cat) & (s["device_type"] == d)]
            co = sub[sub["max_step"] >= 3]
            row[f"{d.lower()}_sessions"] = len(sub)
            row[f"{d.lower()}_conversion_pct"] = pct(sub["is_converted"].mean()) if len(sub) else np.nan
            row[f"{d.lower()}_shipping_drop_pct"] = (
                round((1 - (co["max_step"] >= 4).sum() / max(len(co), 1)) * 100, 2) if len(co) else np.nan
            )
        row["conversion_gap_pp"] = round(row["desktop_conversion_pct"] - row["mobile_conversion_pct"], 2)
        row["shipping_gap_pp"] = round(row["mobile_shipping_drop_pct"] - row["desktop_shipping_drop_pct"], 2)
        gap_rows.append(row)
    gap = pd.DataFrame(gap_rows).sort_values("conversion_gap_pp", ascending=False)
    gap.to_csv(TABLES / "category_device_gap.csv", index=False)

    # =====================================================================
    # 8. Fix prioritization (product team) + recovery playbook (CRM)
    # =====================================================================
    ship_count = len(shipping_stage)
    mobile_ship = int(((shipping_stage["device_type"] == "Mobile")).sum())
    pay_count = len(payment_stage)
    extra_cost_reach = reason_reach(ab, "Cart", "Extra shipping costs too high")
    delivery_reach = (reason_reach(ab, "Cart", "Delivery too slow")
                      + reason_reach(ab, "Shipping / address form", "Delivery too slow"))
    m_ship = s[(s["device_type"] == "Mobile") & (s["max_step"] >= 3)]
    d_ship = s[(s["device_type"] == "Desktop") & (s["max_step"] >= 3)]
    m_ship_drop = (1 - (m_ship["max_step"] >= 4).mean()) * 100
    d_ship_drop = (1 - (d_ship["max_step"] >= 4).mean()) * 100
    m_form_reason = (
        shipping_stage[(shipping_stage["device_type"] == "Mobile")
                       & (shipping_stage["abandon_reason"] != "not_specified")]["abandon_reason"]
        .value_counts(normalize=True)
    )
    form_share = m_form_reason.get("Address form too long", 0) * 100
    forced_share = m_form_reason.get("Forced account creation", 0) * 100

    initiatives = [
        dict(
            initiative="Guest checkout + address autofill + PIN-code lookup",
            funnel_step="Shipping / address form",
            owner="Checkout product squad",
            reach_sessions=ship_count,
            assumed_uplift_pct=20.0,
            impact_score=3,
            confidence_pct=90,
            effort_weeks=6,
            evidence=(f"{ship_count:,} shoppers left at the address step; "
                      f"mobile drop {m_ship_drop:.1f}% vs desktop {d_ship_drop:.1f}%; "
                      f"on mobile, address form ({form_share:.1f}%) and forced account "
                      f"({forced_share:.1f}%) dominate cited reasons"),
        ),
        dict(
            initiative="One-tap UPI + card retry + alternate payment fallback",
            funnel_step="Payment method / authorization",
            owner="Payments squad",
            reach_sessions=pay_count,
            assumed_uplift_pct=18.0,
            impact_score=2,
            confidence_pct=85,
            effort_weeks=4,
            evidence=(f"{pay_count:,} shoppers left at the payment step "
                      f"({int(perf['failed_sessions'].sum()):,} after reaching the payment page); "
                      f"top errors are OTP timeout and card decline; UPI succeeds at "
                      f"{float(perf.loc[perf['payment_method'] == 'UPI', 'success_rate_pct'].iloc[0]):.1f}%"),
        ),
        dict(
            initiative="All-in price + shipping calculator before checkout",
            funnel_step="Cart / checkout start",
            owner="Pricing & storefront squad",
            reach_sessions=extra_cost_reach,
            assumed_uplift_pct=10.0,
            impact_score=2,
            confidence_pct=70,
            effort_weeks=3,
            evidence=(f"About {extra_cost_reach:,} cart abandoners cite extra shipping costs; "
                      f"the fee applies below the INR 1,499 free-shipping threshold"),
        ),
        dict(
            initiative="Mobile one-page checkout + page-speed budget",
            funnel_step="Shipping / address form (mobile)",
            owner="Mobile engineering",
            reach_sessions=mobile_ship,
            assumed_uplift_pct=10.0,
            impact_score=2,
            confidence_pct=60,
            effort_weeks=8,
            evidence=(f"Mobile checkout completion trails desktop by "
                      f"{m_ship_drop - d_ship_drop:.1f} pp through the address step; "
                      f"sequence after the guest-checkout fix"),
        ),
        dict(
            initiative="Delivery-date transparency on PDP and cart",
            funnel_step="Cart / shipping form",
            owner="Logistics + storefront",
            reach_sessions=delivery_reach,
            assumed_uplift_pct=6.0,
            impact_score=1,
            confidence_pct=60,
            effort_weeks=2,
            evidence=(f"About {delivery_reach:,} abandoners cite slow delivery before payment"),
        ),
    ]
    fixes = pd.DataFrame(initiatives)
    fixes["expected_incremental_orders"] = (fixes["reach_sessions"] * fixes["assumed_uplift_pct"] / 100).round(0).astype(int)
    fixes["expected_incremental_revenue_inr"] = (fixes["expected_incremental_orders"] * aov).round(0)
    fixes["rice_score"] = (
        fixes["reach_sessions"] * (fixes["impact_score"] / 3)
        * (fixes["confidence_pct"] / 100) / fixes["effort_weeks"]
    ).round(1)
    fixes = fixes.sort_values("rice_score", ascending=False).reset_index(drop=True)
    fixes["priority"] = range(1, len(fixes) + 1)
    fixes["rank_label"] = fixes["priority"].astype(str) + ". " + fixes["initiative"]
    fixes.to_csv(TABLES / "fix_prioritization.csv", index=False)

    recovery = pd.DataFrame([{
        "initiative": "Abandoned-cart email / WhatsApp / push sequence",
        "owner": "Growth & CRM",
        "reach_sessions": int((s["max_step"].between(2, 5)).sum()),
        "assumed_recovery_pct": 4.0,
        "effort_weeks": 2,
        "expected_incremental_orders": int(round((s["max_step"].between(2, 5)).sum() * .04)),
        "expected_incremental_revenue_inr": round((s["max_step"].between(2, 5)).sum() * .04 * aov, 0),
        "note": "Parallel CRM play, not a checkout product fix; low effort, broad reach.",
    }])
    recovery.to_csv(TABLES / "recovery_playbook.csv", index=False)

    # =====================================================================
    # 9. Experiment design
    # =====================================================================
    mob_checkout = s[(s["device_type"] == "Mobile") & (s["max_step"] >= 3)]
    baseline_ship = float((mob_checkout["max_step"] >= 4).mean())
    mde = .10
    p2 = min(.99, baseline_ship * (1 + mde))
    n_ship = sample_size(baseline_ship, p2)
    eligible_ship_day = len(mob_checkout) / 365
    days_ship = int(np.ceil(n_ship / max(eligible_ship_day / 2, .01)))

    pay_page = s[s["max_step"] >= 4]
    baseline_pay = float(pay_page["is_converted"].mean())
    p2_pay = min(.99, baseline_pay * (1 + .08))
    n_pay = sample_size(baseline_pay, p2_pay)
    eligible_pay_day = len(pay_page) / 365
    days_pay = int(np.ceil(n_pay / max(eligible_pay_day / 2, .01)))

    experiments = pd.DataFrame([
        {
            "experiment": "Guest checkout + address autofill (mobile)",
            "hypothesis": "Removing forced account creation and auto-filling the address lifts shipping-step completion by at least 10% relative.",
            "primary_metric": "Shipping-step completion (checkout start -> shipping completed)",
            "baseline_pct": round(baseline_ship * 100, 2),
            "mde_relative_pct": 10.0,
            "alpha": .05,
            "power": .80,
            "sample_per_variant": n_ship,
            "eligible_sessions_per_day": round(eligible_ship_day, 1),
            "min_duration_days": days_ship,
            "recommended_duration_days": max(days_ship, 28),
            "guardrails": "Payment success %, AOV, return/cancel rate, page load < 2.5s",
        },
        {
            "experiment": "Payment retry + alternate method fallback",
            "hypothesis": "Automatic retry and a one-tap fallback recover at least 8% relative of failed payment-page sessions.",
            "primary_metric": "Payment-page success (shipping completed -> order placed)",
            "baseline_pct": round(baseline_pay * 100, 2),
            "mde_relative_pct": 8.0,
            "alpha": .05,
            "power": .80,
            "sample_per_variant": n_pay,
            "eligible_sessions_per_day": round(eligible_pay_day, 1),
            "min_duration_days": days_pay,
            "recommended_duration_days": max(days_pay, 28),
            "guardrails": "Fraud/chargeback rate, duplicate orders, payment latency",
        },
    ])
    experiments.to_csv(TABLES / "experiment_design.csv", index=False)

    # =====================================================================
    # 10. Plots
    # =====================================================================
    # 09 - overall funnel
    fig, ax = plt.subplots(figsize=(10, 5.6))
    y = np.arange(6, -1, -1)
    colors = [SKY, SKY, SKY, NAVY, ORANGE, ORANGE, TEAL]
    bars = ax.barh(y, funnel["sessions_reached"], color=colors, height=.68)
    ax.set_yticks(y)
    ax.set_yticklabels(funnel["step_name"])
    ax.set_xlabel("Sessions reaching step")
    ax.set_xlim(0, total * 1.18)
    for b, n, pct_total, pct_prev in zip(
        bars, funnel["sessions_reached"], funnel["pct_of_total_sessions"],
        funnel["pct_of_previous_step"],
    ):
        ax.text(b.get_width() + total * .01, b.get_y() + b.get_height() / 2,
                f"{n:,} ({pct_total:.1f}% of sessions | {pct_prev:.0f}% of prev.)",
                va="center", fontsize=8.5)
    ax.axvspan(0, 0, color="white")
    ax.set_title("The 7-step Kartly funnel: the address step is the biggest checkout leak")
    save(fig, "09_overall_funnel.png")

    # 10 - step drop-off, split pre-checkout vs inside checkout
    pre = funnel[funnel["drop_off_stage"].isin(["Product page", "Cart"])].copy()
    post = funnel[funnel["drop_off_stage"].isin(
        ["Shipping / address form", "Payment method", "Payment authorization"]
    )].copy()
    pre["label"] = pre["drop_off_stage"] + "  (" + pre["step_name"] + ")"
    post["label"] = post["drop_off_stage"] + "  (" + post["step_name"] + ")"
    pre = pre.sort_values("drop_off_pct_of_previous")
    post = post.sort_values("drop_off_pct_of_previous")
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.9), gridspec_kw={"width_ratios": [1, 1.1]})
    for ax, d, title in [
        (axes[0], pre, "Before checkout: browse → cart is the\nlargest volumetric drop"),
        (axes[1], post, "Inside checkout: shipping / address\nis the biggest leak"),
    ]:
        colors = [ORANGE if x == d["drop_off_pct_of_previous"].max() else NAVY
                  for x in d["drop_off_pct_of_previous"]]
        bars = ax.barh(d["label"], d["drop_off_pct_of_previous"], color=colors)
        for b, v, n in zip(bars, d["drop_off_pct_of_previous"], d["drop_off_sessions"]):
            ax.text(v + .8, b.get_y() + b.get_height() / 2,
                    f"{v:.1f}%  ({n:,})", va="center", fontsize=8.5)
        ax.set_xlabel("Drop-off from previous step (%)")
        ax.set_ylabel("")
        ax.set_xlim(0, max(d["drop_off_pct_of_previous"]) * 1.3)
        ax.set_title(title)
    save(fig, "10_step_dropoff.png")

    # 11 - device step conversion (checkout)
    labels = ["Checkout -> Shipping", "Shipping -> Payment", "Payment -> Order"]
    steps = [4, 5, 6]
    fig, ax = plt.subplots(figsize=(9.5, 5))
    width = .26
    x = np.arange(len(labels))
    for j, d in enumerate(DEVICE_ORDER):
        sub = s[s["device_type"] == d]
        vals = []
        for st in steps:
            prev = (sub["max_step"] >= st - 1).sum()
            cur = (sub["max_step"] >= st).sum()
            vals.append(cur / max(prev, 1) * 100)
        bars = ax.bar(x + (j - 1) * width, vals, width, label=d,
                      color=[ORANGE, NAVY, GOLD][j])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v:.1f}%",
                    ha="center", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Step conversion (%)")
    ax.set_ylim(0, 108)
    ax.legend(frameon=False, ncol=3, loc="lower center")
    ax.set_title("Mobile trails desktop most at the shipping/address step")
    save(fig, "11_device_checkout_conversion.png")

    # 12 - dropoff heatmap
    heat = matrix.set_index("drop_off_stage")[
        ["mobile_dropoff_pct", "desktop_dropoff_pct", "tablet_dropoff_pct"]
    ].rename(columns={"mobile_dropoff_pct": "Mobile", "desktop_dropoff_pct": "Desktop",
                      "tablet_dropoff_pct": "Tablet"})
    fig, ax = plt.subplots(figsize=(8.2, 5.4))
    sns.heatmap(heat, annot=True, fmt=".1f", cmap="Reds", linewidths=1, linecolor="white",
                cbar_kws={"label": "Drop-off (%)"}, ax=ax)
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.set_title("Drop-off heatmap: mobile loses more at every checkout step")
    ax.add_patch(Rectangle((0, 3), 3, 1, fill=False, edgecolor=ORANGE, lw=3))
    save(fig, "12_dropoff_heatmap.png")

    # 13 - mobile gap by category
    g = gap.sort_values("conversion_gap_pp")
    fig, ax = plt.subplots(figsize=(9.5, 5))
    colors = [ORANGE if v > 0 else TEAL for v in g["conversion_gap_pp"]]
    bars = ax.barh(g["primary_category"], g["conversion_gap_pp"], color=colors)
    for b, v in zip(bars, g["conversion_gap_pp"]):
        ax.text(v + (.05 if v >= 0 else -.05), b.get_y() + b.get_height() / 2,
                f"{v:+.2f} pp", va="center", ha="left" if v >= 0 else "right", fontsize=9)
    ax.axvline(0, color=GREY, lw=1)
    ax.set_xlabel("Desktop conversion minus mobile conversion (pp)")
    ax.set_ylabel("")
    ax.set_xlim(min(g["conversion_gap_pp"]) - .4, max(g["conversion_gap_pp"]) + .7)
    ax.set_title("The mobile conversion gap exists in every category - widest in electronics")
    save(fig, "13_mobile_gap_by_category.png")

    # 14 - reason mix heatmap
    spec = reason_counts[reason_counts["abandon_reason"] != "not_specified"]
    stages_for_heat = ["Product page", "Cart", "Shipping / address form",
                       "Payment method", "Payment authorization"]
    pivot = spec.pivot_table(index="abandon_reason", columns="abandon_stage",
                             values="share_of_step_responses_pct", fill_value=0)
    pivot = pivot.reindex(columns=stages_for_heat, fill_value=0)
    keep = spec.groupby("abandon_reason")["responses"].sum().nlargest(9).index
    pivot = pivot.reindex(keep).fillna(0)
    other = (100 - pivot.sum()).clip(lower=0)
    pivot.loc["Other reasons"] = other
    fig, ax = plt.subplots(figsize=(9.4, 6.2))
    sns.heatmap(pivot, annot=True, fmt=".1f", cmap="YlOrRd", linewidths=.8,
                linecolor="white", cbar_kws={"label": "Share of specified reasons (%)"}, ax=ax)
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.set_title("Different stages fail for different reasons")
    save(fig, "14_reasons_by_step.png")

    # 15 - shipping reasons mobile vs desktop
    ship_reasons = reason_dev[reason_dev["abandon_stage"] == "Shipping / address form"]
    totals = (ship_reasons.groupby("abandon_reason")["responses"].sum()
              .nlargest(6).index.tolist())
    sr = ship_reasons[ship_reasons["abandon_reason"].isin(totals)]
    sr = sr.pivot(index="abandon_reason", columns="device_type", values="share_pct").fillna(0)
    sr = sr.reindex(totals).sort_values("Mobile")
    fig, ax = plt.subplots(figsize=(9.6, 5.2))
    yy = np.arange(len(sr))
    h = .36
    ax.barh(yy + h / 2, sr["Mobile"], h, color=ORANGE, label="Mobile")
    ax.barh(yy - h / 2, sr["Desktop"], h, color=NAVY, label="Desktop")
    for i, (m, d) in enumerate(zip(sr["Mobile"], sr["Desktop"])):
        ax.text(m + .4, i + h / 2, f"{m:.1f}%", va="center", fontsize=8)
        ax.text(d + .4, i - h / 2, f"{d:.1f}%", va="center", fontsize=8)
    ax.set_yticks(yy)
    ax.set_yticklabels(sr.index)
    ax.set_xlabel("Share of specified shipping-step reasons (%)")
    ax.set_ylabel("")
    ax.legend(frameon=False, loc="lower right")
    ax.set_xlim(0, max(sr.max()) * 1.25)
    ax.set_title("Mobile abandonment is about form friction, not price")
    save(fig, "15_shipping_reasons_device.png")

    # 16 - payment success
    pp = perf[perf["payment_method"].isin(["UPI", "Card", "Netbanking", "Wallet", "COD"])]
    pp = pp.sort_values("success_rate_pct")
    fig, ax = plt.subplots(figsize=(9.5, 5))
    bars = ax.barh(pp["payment_method"], pp["success_rate_pct"], color=TEAL)
    for b, v, f in zip(bars, pp["success_rate_pct"], pp["failed_sessions"]):
        ax.text(v + .6, b.get_y() + b.get_height() / 2,
                f"{v:.1f}%  ({int(f):,} failed)", va="center", fontsize=9)
    ax.set_xlabel("Payment success rate (%)")
    ax.set_ylabel("")
    ax.set_xlim(0, 108)
    ax.set_title("Payment failures cluster in cards and netbanking")
    save(fig, "16_payment_success.png")

    # 17 - revenue at risk
    rr = risk.sort_values("abandoned_cart_value_inr")
    fig, ax = plt.subplots(figsize=(9.6, 5))
    bars = ax.barh(rr["abandon_stage"], rr["abandoned_cart_value_inr"] / 100_000, color=ORANGE)
    for b, v, n in zip(bars, rr["abandoned_cart_value_inr"] / 100_000, rr["abandoned_sessions"]):
        ax.text(v + 5, b.get_y() + b.get_height() / 2,
                f"INR {v:,.0f} lakh  ({n:,} sessions)", va="center", fontsize=9)
    ax.set_xlabel("Abandoned cart value (INR lakh)")
    ax.set_ylabel("")
    ax.set_xlim(0, (rr["abandoned_cart_value_inr"] / 100_000).max() * 1.38)
    ax.set_title("INR 10.9 crore sits in abandoned carts; checkout stages hold INR 4.2 crore")
    save(fig, "17_revenue_at_risk.png")

    # 18 - time of day funnel quality
    tod = (
        s.groupby("time_of_day")
        .agg(sessions=("session_id", "count"),
             orders=("is_converted", "sum"),
             checkouts=("max_step", lambda x: int((x >= 3).sum())),
             shipping=("max_step", lambda x: int((x >= 4).sum())))
        .reindex(["Night (00-05)", "Morning (06-11)", "Afternoon (12-16)",
                  "Evening (17-20)", "Late evening (21-23)"])
        .reset_index()
    )
    tod["conversion_pct"] = tod["orders"] / tod["sessions"] * 100
    tod["checkout_completion_pct"] = tod["orders"] / tod["checkouts"].replace(0, np.nan) * 100
    tod["shipping_drop_pct"] = (1 - tod["shipping"] / tod["checkouts"].replace(0, np.nan)) * 100
    tod.to_csv(TABLES / "time_of_day_funnel.csv", index=False)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    sns.barplot(data=tod, x="time_of_day", y="conversion_pct", color=NAVY, ax=axes[0])
    axes[0].set_title("Session conversion by time of day")
    axes[0].set_ylabel("Conversion (%)")
    axes[0].set_xlabel("")
    axes[0].tick_params(axis="x", rotation=25)
    sns.barplot(data=tod, x="time_of_day", y="checkout_completion_pct", color=ORANGE, ax=axes[1])
    axes[1].set_title("Checkout completion by time of day")
    axes[1].set_ylabel("Orders / checkout starts (%)")
    axes[1].set_xlabel("")
    axes[1].tick_params(axis="x", rotation=25)
    save(fig, "18_time_of_day_checkout.png")

    # 19 - priority matrix
    fx = fixes.copy()
    fig, ax = plt.subplots(figsize=(9.4, 5.8))
    sizes = 120 + (fx["reach_sessions"] / fx["reach_sessions"].max()) * 900
    scatter = ax.scatter(fx["effort_weeks"], fx["expected_incremental_revenue_inr"] / 100_000,
                         s=sizes, c=fx["rice_score"], cmap="viridis", alpha=.85,
                         edgecolor="white", linewidth=2)
    for _, row in fx.iterrows():
        ax.annotate(f"#{int(row['priority'])}", (row["effort_weeks"], row["expected_incremental_revenue_inr"] / 100_000),
                    xytext=(10, 8), textcoords="offset points", fontsize=10, fontweight="bold")
        ax.annotate(row["initiative"][:28], (row["effort_weeks"], row["expected_incremental_revenue_inr"] / 100_000),
                    xytext=(10, -12), textcoords="offset points", fontsize=7.5, color=GREY)
    ax.set_xlabel("Engineering effort (person-weeks)")
    ax.set_ylabel("Expected incremental revenue (INR lakh)")
    ax.set_title("Fix-first matrix: guest checkout + address autofill wins")
    cbar = fig.colorbar(scatter, ax=ax)
    cbar.set_label("RICE score")
    ax.set_xlim(0, fx["effort_weeks"].max() + 2)
    ax.set_ylim(0, (fx["expected_incremental_revenue_inr"] / 100_000).max() * 1.25)
    save(fig, "19_priority_matrix.png")

    # =====================================================================
    # 11. Console recap
    # =====================================================================
    print("\n== funnel analysis complete ==")
    print(f"Conversion            : {orders / total * 100:.2f}%")
    print(f"Cart abandonment      : {cart_abandonment:.2f}%")
    print(f"Checkout completion   : {checkout_completion:.2f}%")
    print(f"Biggest checkout drop : {top_checkout['drop_off_stage']} "
          f"({top_checkout['drop_off_pct_of_previous']:.1f}%)")
    print(f"Mobile vs desktop     : {mobile_conv:.2f}% vs {desktop_conv:.2f}%")
    print(f"Abandoned value       : INR {abandoned_value:,.0f} ({abandoned_value / 1e7:.2f} crore)")
    print("\nFix ranking:")
    print(fixes[["priority", "initiative", "reach_sessions", "expected_incremental_revenue_inr",
                "effort_weeks", "rice_score"]].to_string(index=False))
    print("\nExperiment sample sizes:")
    print(experiments[["experiment", "baseline_pct", "sample_per_variant",
                       "min_duration_days", "recommended_duration_days"]].to_string(index=False))


if __name__ == "__main__":
    main()
