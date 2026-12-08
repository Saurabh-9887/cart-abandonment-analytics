"""
02_clean_etl.py
---------------
Cleans the raw clickstream and builds the analysis-ready tables.

Cleaning decisions (all logged in outputs/tables/data_quality_report.csv):
  * duplicate events / sessions / orders removed (keep first)
  * event names normalised (e.g. "Add To Cart" -> add_to_cart)
  * step_index re-derived from event_name (raw has 0.2% corruption)
  * invalid timestamps dropped; prices repaired from the product catalog
  * device/category/source labels normalised; missing device -> "Unknown"
  * missing survey reasons -> "not_specified"
  * negative/missing cart values repaired from add_to_cart events
  * order rows reconciled with order_placed events
  * funnel flags derived from the event log, not from survey metadata

Outputs -> data/processed/*.csv
  products_clean.csv, sessions_clean.csv, events_clean.csv, orders_clean.csv
  + outputs/tables/data_quality_report.csv

Run:  python scripts/02_clean_etl.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
TABLES = ROOT / "outputs" / "tables"

CATEGORIES = ["Fashion", "Electronics", "Beauty", "Home & Kitchen", "Sports", "Grocery"]
SOURCES = ["Organic Search", "Paid Search", "Social", "Email", "Direct", "Affiliate"]
STEP_NAMES = [
    "session_start", "product_view", "add_to_cart", "checkout_start",
    "shipping_details", "payment_details", "order_placed",
]
STEP_LABELS = [
    "Session start", "Product view", "Add to cart", "Checkout started",
    "Shipping details completed", "Payment details completed", "Order placed",
]
ABANDON_STAGE = {
    0: "Before product view", 1: "Product page", 2: "Cart",
    3: "Shipping / address form", 4: "Payment method",
    5: "Payment authorization", 6: "Purchased",
}

CAT_MAP = {c.lower(): c for c in CATEGORIES}
CAT_MAP.update({"home & kitchen": "Home & Kitchen", "home_kitchen": "Home & Kitchen",
                "home and kitchen": "Home & Kitchen", "home": "Home & Kitchen"})
SOURCE_MAP = {s.lower(): s for s in SOURCES}
DEVICE_MAP = {"mobile": "Mobile", "desktop": "Desktop", "tablet": "Tablet"}
PAY_MAP = {"upi": "UPI", "card": "Card", "credit card": "Card", "debit card": "Card",
           "netbanking": "Netbanking", "net banking": "Netbanking",
           "wallet": "Wallet", "cod": "COD", "cash on delivery": "COD"}
EVENT_MAP = {
    "session_start": "session_start", "sessionstart": "session_start",
    "product_view": "product_view", "productview": "product_view",
    "view_product": "product_view", "add_to_cart": "add_to_cart",
    "addtocart": "add_to_cart", "cart_add": "add_to_cart",
    "checkout_start": "checkout_start", "start_checkout": "checkout_start",
    "shipping_details": "shipping_details", "shipping_info": "shipping_details",
    "payment_details": "payment_details", "payment_info": "payment_details",
    "order_placed": "order_placed", "purchase": "order_placed",
}
EVENT_STEP = {name: i for i, name in enumerate(STEP_NAMES)}

QUALITY: list[dict] = []


def q(table: str, check: str, affected: int, total: int, action: str) -> None:
    QUALITY.append({
        "table": table,
        "check": check,
        "rows_affected": int(affected),
        "pct_of_table": round(100 * affected / total, 3) if total else 0.0,
        "action": action,
    })


def normalise_text(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip()


def normalise_map(series: pd.Series, mapping: dict, fallback: str = "Unknown") -> pd.Series:
    s = normalise_text(series).str.lower().map(mapping)
    return s.fillna(fallback).astype(object)


def main() -> None:
    PROC.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)

    # =====================================================================
    # 1. Products
    # =====================================================================
    products = pd.read_csv(RAW / "products.csv", dtype={"product_id": str})
    n_prod = len(products)
    products["category"] = normalise_map(products["category"], CAT_MAP, "Other")
    products["price"] = pd.to_numeric(products["price"], errors="coerce")
    bad_prod_price = int((products["price"].isna() | (products["price"] <= 0)).sum())
    if bad_prod_price:
        products.loc[products["price"].isna() | (products["price"] <= 0), "price"] = products["price"].median()
    products = products.drop_duplicates("product_id").reset_index(drop=True)
    q("products", "duplicate product ids", n_prod - len(products), n_prod, "removed duplicates")
    q("products", "invalid prices repaired", bad_prod_price, n_prod, "replaced with median")
    products.to_csv(PROC / "products_clean.csv", index=False)
    product_price = products.set_index("product_id")["price"].to_dict()
    product_cat = products.set_index("product_id")["category"].to_dict()

    # =====================================================================
    # 2. Events
    # =====================================================================
    events = pd.read_csv(
        RAW / "events_raw.csv",
        dtype={"event_id": str, "session_id": str, "product_id": str},
        low_memory=False,
    )
    n_ev = len(events)

    raw_display = events["event_name"].astype("string").str.strip()
    events["event_name_clean"] = (
        raw_display.str.lower().str.replace(r"[\s\-]+", "_", regex=True).map(EVENT_MAP)
    )
    bad_names = int(events["event_name_clean"].isna().sum())
    variants = int((events["event_name_clean"].notna()
                    & (raw_display.str.lower() != events["event_name_clean"])).sum())
    events = events[events["event_name_clean"].notna()].copy()
    events["event_name"] = events["event_name_clean"]
    events.drop(columns=["event_name_clean"], inplace=True)

    # re-derive the step from the event name; raw step_index is untrusted
    raw_step = events["step_index"].copy()
    events["step_index"] = events["event_name"].map(EVENT_STEP).astype("int8")
    bad_steps = int((raw_step != events["step_index"]).sum())
    q("events", "event_name variants normalised", variants, n_ev, "canonical event names")
    q("events", "invalid event names dropped", bad_names, n_ev, "dropped rows")
    q("events", "raw step_index corrected", bad_steps, n_ev, "re-derived from event_name")

    events["event_timestamp"] = pd.to_datetime(events["event_timestamp"], errors="coerce")
    bad_ts = int(events["event_timestamp"].isna().sum())
    events = events[events["event_timestamp"].notna()].copy()
    out_of_period = int((~events["event_timestamp"].dt.year.eq(2025)).sum())
    events = events[events["event_timestamp"].dt.year.eq(2025)].copy()
    q("events", "invalid timestamps dropped", bad_ts, n_ev, "dropped rows")
    q("events", "timestamps outside 2025 dropped", out_of_period, n_ev, "dropped rows")

    # duplicates (same event_id and exact duplicates)
    dup_id = int(events.duplicated("event_id").sum())
    events = events.drop_duplicates("event_id", keep="first")
    dup_exact = int(events.duplicated(subset=["session_id", "event_timestamp", "event_name"]).sum())
    events = events.drop_duplicates(subset=["session_id", "event_timestamp", "event_name"], keep="first")
    q("events", "duplicate event_id removed", dup_id, n_ev, "kept first")
    q("events", "exact duplicate events removed", dup_exact, n_ev, "kept first")

    events["product_id"] = normalise_text(events["product_id"])
    events["product_id"] = events["product_id"].where(events["product_id"].str.len() > 0)
    events["category"] = events["product_id"].map(product_cat)
    events.loc[events["category"].isna(), "category"] = np.nan
    events["price"] = pd.to_numeric(events["price"], errors="coerce")
    is_product_event = events["event_name"].isin(["product_view", "add_to_cart"])
    bad_price = int((is_product_event & ((events["price"].isna()) | (events["price"] <= 0))).sum())
    events["price"] = events["price"].where(events["price"] > 0)
    events["price"] = events["price"].fillna(events["product_id"].map(product_price))
    events.loc[~events["event_name"].isin(["product_view", "add_to_cart"]), "price"] = np.nan
    q("events", "invalid prices repaired from catalog", bad_price, n_ev,
      "negatives/missing replaced by product price")

    events["quantity"] = pd.to_numeric(events["quantity"], errors="coerce")
    events.loc[events["event_name"] == "add_to_cart", "quantity"] = (
        events.loc[events["event_name"] == "add_to_cart", "quantity"].fillna(1).clip(1, 10)
    )
    events.loc[events["event_name"] != "add_to_cart", "quantity"] = 1
    events["line_value"] = np.where(
        events["event_name"] == "add_to_cart",
        (events["price"].fillna(0) * events["quantity"]).round(2),
        0.0,
    )

    missing_prod = int(
        (events["event_name"].isin(["product_view", "add_to_cart"]) & events["product_id"].isna()).sum()
    )
    q("events", "product events missing product_id", missing_prod, n_ev, "kept; excluded from product joins")

    events = events.sort_values(["session_id", "event_timestamp"]).reset_index(drop=True)
    events.to_csv(PROC / "events_clean.csv", index=False)

    # =====================================================================
    # 3. Sessions + order reconciliation + funnel flags
    # =====================================================================
    sessions = pd.read_csv(
        RAW / "sessions_raw.csv",
        dtype={"session_id": str, "visitor_id": str, "order_id": str},
        low_memory=False,
    )
    n_sess = len(sessions)
    dup_sess = int(sessions.duplicated("session_id").sum())
    sessions = sessions.drop_duplicates("session_id", keep="first").copy()
    q("sessions", "duplicate sessions removed", dup_sess, n_sess, "kept first")

    sessions["session_start"] = pd.to_datetime(sessions["session_start"], errors="coerce")
    bad_start = int(sessions["session_start"].isna().sum())
    sessions = sessions[sessions["session_start"].notna()].copy()
    q("sessions", "invalid session_start dropped", bad_start, n_sess, "dropped rows")

    sessions["device_type_raw"] = sessions["device_type"]
    sessions["device_type"] = normalise_map(sessions["device_type"], DEVICE_MAP, "Unknown")
    missing_device = int((sessions["device_type"] == "Unknown").sum())
    q("sessions", "missing/invalid device imputed", missing_device, n_sess, "set to Unknown")

    sessions["primary_category"] = normalise_map(sessions["primary_category"], CAT_MAP, "Other")
    sessions["traffic_source"] = normalise_map(sessions["traffic_source"], SOURCE_MAP, "Other")
    sessions["browser"] = sessions["browser"].astype("string").str.strip().fillna("Other")
    sessions["city"] = sessions["city"].astype("string").str.strip().str.title().fillna("Unknown")
    sessions["state"] = sessions["state"].astype("string").str.strip().str.title().fillna("Unknown")
    sessions["is_new_visitor"] = pd.to_numeric(sessions["is_new_visitor"], errors="coerce").fillna(1).astype(int)

    for col in ["cart_value", "shipping_fee", "delivery_days_estimate", "payment_attempts"]:
        sessions[col] = pd.to_numeric(sessions[col], errors="coerce")

    neg_cart = int((sessions["cart_value"] < 0).sum())
    sessions.loc[sessions["cart_value"] < 0, "cart_value"] = np.nan
    sessions["cart_value"] = sessions["cart_value"].fillna(0.0)
    sessions["shipping_fee"] = sessions["shipping_fee"].fillna(0.0).clip(lower=0)
    sessions["delivery_days_estimate"] = sessions["delivery_days_estimate"].fillna(4).clip(1, 15)
    q("sessions", "negative cart values repaired", neg_cart, n_sess,
      "replaced from add_to_cart events where possible")

    sessions["payment_method"] = normalise_map(sessions["payment_method"], PAY_MAP, "Not reached")
    sessions["exit_reason"] = sessions["exit_reason"].astype("string").str.strip()
    sessions["exit_reason"] = sessions["exit_reason"].replace({"": pd.NA})
    missing_reason = int((sessions["exit_reason"].isna() & (sessions["exit_stage"] != "Purchased")).sum())
    sessions["exit_reason"] = sessions["exit_reason"].fillna("not_specified")
    q("sessions", "missing exit-survey reasons", missing_reason, n_sess, "set to not_specified")

    # event-derived funnel flags
    ev_agg = events.groupby("session_id").agg(
        n_events=("event_id", "nunique"),
        max_step=("step_index", "max"),
        first_event=("event_timestamp", "min"),
        last_event=("event_timestamp", "max"),
        cart_from_events=("line_value", "sum"),
    )
    sessions = sessions.merge(ev_agg, left_on="session_id", right_index=True, how="left")
    no_events = int(sessions["max_step"].isna().sum())
    sessions["max_step"] = sessions["max_step"].fillna(0).astype(int)
    sessions.loc[sessions["max_step"] < 0, "max_step"] = 0
    sessions["n_events"] = sessions["n_events"].fillna(0).astype(int)
    sessions["cart_from_events"] = sessions["cart_from_events"].fillna(0)
    q("sessions", "sessions with no surviving events", no_events, n_sess,
      "retained at step 0; excluded from event-log reconciliation")

    repaired_cart = int(((sessions["cart_value"] <= 0) & (sessions["cart_from_events"] > 0)).sum())
    sessions.loc[sessions["cart_value"] <= 0, "cart_value"] = sessions.loc[
        sessions["cart_value"] <= 0, "cart_from_events"
    ]
    q("sessions", "cart values rebuilt from events", repaired_cart, n_sess, "used sum of add_to_cart line values")

    # orders
    orders = pd.read_csv(
        RAW / "orders_raw.csv",
        dtype={"order_id": str, "session_id": str, "product_id": str},
        low_memory=False,
    )
    n_ord = len(orders)
    dup_ord = int(orders.duplicated("order_id").sum())
    orders = orders.drop_duplicates("order_id", keep="first").copy()
    q("orders", "duplicate orders removed", dup_ord, n_ord, "kept first")

    orders["order_timestamp"] = pd.to_datetime(orders["order_timestamp"], errors="coerce")
    for col in ["order_value", "item_count", "shipping_fee", "discount_amount"]:
        orders[col] = pd.to_numeric(orders[col], errors="coerce")
    bad_order_value = int((orders["order_value"].isna() | (orders["order_value"] <= 0)).sum())
    orders["order_value"] = orders["order_value"].where(orders["order_value"] > 0)
    orders["order_value"] = orders["order_value"].fillna(
        orders["order_value"].median() if orders["order_value"].notna().any() else 0
    )
    q("orders", "invalid order values repaired", bad_order_value, n_ord, "replaced with median")
    orders["payment_method"] = normalise_map(orders["payment_method"], PAY_MAP, "Unknown")
    orders["device_type"] = normalise_map(orders["device_type"], DEVICE_MAP, "Unknown")
    orders["primary_category"] = normalise_map(orders["primary_category"], CAT_MAP, "Other")
    orders["order_status"] = orders["order_status"].astype("string").str.strip().str.title()
    orders["city"] = orders["city"].astype("string").str.strip().str.title()
    orders["state"] = orders["state"].astype("string").str.strip().str.title()
    orders["is_first_order"] = pd.to_numeric(orders["is_first_order"], errors="coerce").fillna(1).astype(int)
    orders = orders.sort_values("order_timestamp").reset_index(drop=True)

    matched_orders = int(orders["session_id"].isin(sessions["session_id"]).sum())
    unmatched_orders = int(len(orders) - matched_orders)
    q("orders", "orders without a matching session", unmatched_orders, len(orders),
      "audited; none expected")
    orders.to_csv(PROC / "orders_clean.csv", index=False)

    order_join = orders[[
        "order_id", "order_timestamp", "order_value", "order_status", "payment_method",
        "item_count", "discount_amount",
    ]].rename(columns={"payment_method": "payment_method_order",
                       "item_count": "order_item_count",
                       "discount_amount": "order_discount"})
    sessions = sessions.merge(order_join, on="order_id", how="left")

    order_events = sessions["max_step"] >= 6
    has_order = sessions["order_value"].notna()
    forced_by_order = int((has_order & ~order_events).sum())
    sessions.loc[has_order & ~order_events, "max_step"] = 6
    q("sessions", "conversions recovered from order rows", forced_by_order, n_sess,
      "set max_step = 6")

    converted_no_order = int(((sessions["max_step"] == 6) & ~has_order).sum())
    if converted_no_order:
        fill_val = (sessions["cart_value"] + sessions["shipping_fee"]).where(sessions["max_step"] == 6)
        sessions.loc[sessions["max_step"] == 6, "order_value"] = sessions.loc[
            sessions["max_step"] == 6, "order_value"
        ].fillna(fill_val)
        sessions.loc[sessions["max_step"] == 6, "order_status"] = sessions.loc[
            sessions["max_step"] == 6, "order_status"
        ].fillna("Unknown")
    q("sessions", "order_placed sessions without order row", converted_no_order, n_sess,
      "order value imputed from cart")

    sessions["is_converted"] = (sessions["max_step"] == 6).astype(int)
    sessions["abandon_stage"] = sessions["max_step"].map(ABANDON_STAGE).fillna("Before product view")
    sessions["abandon_reason"] = np.where(
        sessions["is_converted"] == 1, "purchase", sessions["exit_reason"]
    )
    sessions["last_step_name"] = sessions["max_step"].map(
        {i: name for i, name in enumerate(STEP_NAMES)}
    ).fillna("none")

    sessions["order_value"] = sessions["order_value"].fillna(0.0).clip(lower=0)
    sessions["order_status"] = sessions["order_status"].fillna("No order")
    sessions["revenue_realized"] = np.where(
        sessions["order_status"].isin(["Delivered", "Shipped"]), sessions["order_value"], 0.0
    )
    sessions["order_id"] = sessions["order_id"].fillna("")

    sessions["payment_method"] = sessions["payment_method"].replace({"Not reached": np.nan})
    sessions["payment_method"] = sessions["payment_method"].fillna(sessions["payment_method_order"])
    sessions.loc[(sessions["max_step"] >= 5) & sessions["payment_method"].isna(), "payment_method"] = "Unknown"
    sessions["payment_method"] = sessions["payment_method"].fillna("Not reached")

    sessions["payment_attempts"] = sessions["payment_attempts"].fillna(0).astype(int)
    sessions.loc[sessions["max_step"] >= 5, "payment_attempts"] = sessions.loc[
        sessions["max_step"] >= 5, "payment_attempts"
    ].replace(0, 1)
    sessions["payment_error"] = sessions["payment_error"].astype("string").str.strip()
    sessions["payment_error"] = sessions["payment_error"].replace({"": pd.NA})
    sessions.loc[(sessions["max_step"] == 5) & sessions["payment_error"].isna(), "payment_error"] = "unknown"
    sessions["payment_error"] = sessions["payment_error"].fillna("not_applicable")

    sessions["first_event"] = pd.to_datetime(sessions["first_event"])
    sessions["last_event"] = pd.to_datetime(sessions["last_event"])
    sessions["duration_sec"] = (
        (sessions["last_event"] - sessions["first_event"]).dt.total_seconds().fillna(0).clip(lower=0)
    )
    sessions["revenue_at_risk"] = np.where(
        (sessions["is_converted"] == 0) & (sessions["max_step"] >= 2) & (sessions["cart_value"] > 0),
        (sessions["cart_value"] + sessions["shipping_fee"]).round(2),
        0.0,
    )

    start = sessions["session_start"]
    hour = start.dt.hour
    sessions["time_of_day"] = pd.cut(
        hour, bins=[-1, 5, 11, 16, 20, 23],
        labels=["Night (00-05)", "Morning (06-11)", "Afternoon (12-16)",
                "Evening (17-20)", "Late evening (21-23)"],
    ).astype(str)
    sessions["day_of_week"] = start.dt.dayofweek.astype(int)
    sessions["day_name"] = start.dt.day_name()
    sessions["is_weekend"] = (sessions["day_of_week"] >= 5).astype(int)
    sessions["session_hour"] = start.dt.hour.astype(int)
    sessions["session_date"] = start.dt.strftime("%Y-%m-%d")
    sessions["month"] = start.dt.to_period("M").astype(str)
    sessions["month_name"] = start.dt.strftime("%b")
    sessions["week"] = start.dt.isocalendar().week.astype(int)

    # event-evidence audit: does every reached step have a surviving event?
    step_flags = events.assign(one=1).pivot_table(
        index="session_id", columns="step_index", values="one", aggfunc="max", fill_value=0
    )
    step_flags = step_flags.reindex(sessions["session_id"].values, fill_value=0)
    violations = 0
    for st in range(1, 7):
        expected = (sessions["max_step"].values >= st)
        actual = step_flags.get(st, pd.Series(0, index=range(len(sessions)))).values == 1
        violations += int((expected & ~actual).sum())
    q("sessions", "sessions reaching a step without its event", violations, n_sess,
      "corrupt timestamps dropped; max_step remains authoritative")

    # Final column order
    sessions = sessions[[
        "session_id", "visitor_id", "session_start", "device_type", "browser",
        "traffic_source", "city", "state", "is_new_visitor", "primary_category",
        "landing_page", "cart_value", "shipping_fee", "delivery_days_estimate",
        "payment_method", "payment_attempts", "payment_error", "max_step",
        "last_step_name", "abandon_stage", "abandon_reason", "is_converted",
        "order_id", "order_value", "order_status", "revenue_realized",
        "n_events", "duration_sec", "revenue_at_risk", "time_of_day",
        "day_of_week", "day_name", "is_weekend", "session_hour", "session_date",
        "month", "month_name", "week",
    ]]
    for col in ["session_start", "first_event", "last_event", "order_timestamp"]:
        if col in sessions.columns:
            sessions[col] = pd.to_datetime(sessions[col]).dt.strftime("%Y-%m-%d %H:%M:%S")
    if "order_timestamp" in sessions.columns:
        sessions["order_timestamp"] = sessions["order_timestamp"].fillna("")
    sessions.to_csv(PROC / "sessions_clean.csv", index=False)

    # =====================================================================
    # 4. Summary + quality report
    # =====================================================================
    quality = pd.DataFrame(QUALITY)
    quality.to_csv(TABLES / "data_quality_report.csv", index=False)

    conv = sessions["is_converted"].mean() * 100
    carts = int((sessions["max_step"] >= 2).sum())
    cart_abandon = (1 - sessions["is_converted"].sum() / max(carts, 1)) * 100
    print("== ETL complete ==")
    print(f"sessions clean : {len(sessions):,}")
    print(f"events clean   : {len(events):,}")
    print(f"orders clean   : {len(orders):,}")
    print(f"conversion     : {conv:.2f}%")
    print(f"cart abandon   : {cart_abandon:.2f}%")
    print(f"revenue        : INR {sessions['order_value'].sum():,.0f}")
    print(f"quality checks : {len(quality)}")
    print("\nTop data-quality issues:")
    print(quality.sort_values("rows_affected", ascending=False).head(8).to_string(index=False))


if __name__ == "__main__":
    main()
