"""
01_generate_data.py
-------------------
Generates a realistic, reproducible e-commerce clickstream for the
"CART ABANDONMENT PATTERN ANALYSIS" project.

Business context
----------------
Kartly is a fictional Indian D2C multi-category store. The generator simulates
12 months (2025) of session-level behaviour across a 7-step checkout funnel:

    0 session_start -> 1 product_view -> 2 add_to_cart -> 3 checkout_start
      -> 4 shipping_details -> 5 payment_details -> 6 order_placed

The probabilities are calibrated to public benchmarks:
  * ~70% cart abandonment (Baymard Institute: 70.2% average)
  * mobile converts worse than desktop, especially on forms and payments
  * electronics has the weakest checkout completion (price comparison)
  * evening traffic peak but lower purchase intent late at night
  * payment failures concentrate in cards / netbanking (OTP, bank pages)

Data is synthetic but intentionally messy (duplicates, casing variants, bad
prices, missing devices, invalid timestamps) so the ETL is real work, not
decoration. Every number in this project is reproducible from this script.

Outputs -> data/raw/*.csv
  products.csv, sessions_raw.csv, events_raw.csv, orders_raw.csv

Run:  python scripts/01_generate_data.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"

SEED = 20251206
N_SESSIONS = 400_000
START = pd.Timestamp("2025-01-01")
END = pd.Timestamp("2025-12-31")
MAX_VIEWS = 5

STEP_NAMES = [
    "session_start",
    "product_view",
    "add_to_cart",
    "checkout_start",
    "shipping_details",
    "payment_details",
    "order_placed",
]
STEP_LABELS = [
    "Session start",
    "Product view",
    "Add to cart",
    "Checkout started",
    "Shipping details completed",
    "Payment details completed",
    "Order placed",
]

CATEGORIES = ["Fashion", "Electronics", "Beauty", "Home & Kitchen", "Sports", "Grocery"]
CAT_CODE = {"Fashion": "F", "Electronics": "E", "Beauty": "B",
            "Home & Kitchen": "H", "Sports": "S", "Grocery": "G"}
CAT_MEDIAN = {"Fashion": 1_199, "Electronics": 3_999, "Beauty": 649,
              "Home & Kitchen": 1_499, "Sports": 1_099, "Grocery": 599}
CAT_RANGE = {"Fashion": (399, 4_999), "Electronics": (799, 29_999),
             "Beauty": (199, 2_499), "Home & Kitchen": (399, 5_999),
             "Sports": (299, 4_999), "Grocery": (149, 1_999)}
CAT_BASE_WEIGHT = {"Fashion": .30, "Electronics": .22, "Beauty": .16,
                   "Home & Kitchen": .14, "Sports": .10, "Grocery": .08}
CAT_DEVICE_MULT = {
    "Mobile": {"Fashion": 1.25, "Electronics": .72, "Beauty": 1.28,
               "Home & Kitchen": .88, "Sports": 1.00, "Grocery": 1.12},
    "Desktop": {"Fashion": .78, "Electronics": 1.55, "Beauty": .82,
                "Home & Kitchen": 1.22, "Sports": 1.05, "Grocery": .82},
    "Tablet": {"Fashion": 1.00, "Electronics": 1.05, "Beauty": 1.00,
               "Home & Kitchen": 1.00, "Sports": 1.00, "Grocery": .95},
}

PRODUCT_NAMES = {
    "Fashion": [
        "Slim Fit Cotton Kurta", "Oversized Graphic Tee", "High-Rise Denim Jeans",
        "Block Print Cotton Saree", "Everyday Running Sneakers", "Leather Penny Loafers",
        "Relaxed Linen Shirt", "Embroidered Dupatta Set", "Cropped Denim Jacket",
        "Solid Polo T-Shirt",
    ],
    "Electronics": [
        "TWS Earbuds Pro", "Smartwatch S2", "Bluetooth Speaker Boom",
        "20000mAh Fast Power Bank", "Mechanical Gaming Keyboard", "1080p Streaming Webcam",
        "Noise Cancelling Headphones", "65W GaN Charger", "Smart Home Plug Mini",
        "Portable Projector Lite",
    ],
    "Beauty": [
        "Vitamin C Face Serum", "Matte Liquid Lipstick", "Gentle Foaming Cleanser",
        "SPF 50 Sunscreen Gel", "Onion Hair Oil", "Hydrating Face Mist",
        "Retinol Night Cream", "Kajal Pencil Duo", "Exfoliating Body Scrub",
        "Aloe Vera Gel",
    ],
    "Home & Kitchen": [
        "Non-Stick Cookware Set", "King Bedsheet Set", "Stackable Storage Box",
        "Ceramic Table Lamp", "Coffee Mug Set of 6", "Airtight Pantry Jar Set",
        "Microfibre Bath Towel", "Bamboo Chopping Board", "Wall Mounted Organiser",
        "Cotton Cushion Cover Pair",
    ],
    "Sports": [
        "Anti-Slip Yoga Mat", "Adjustable Dumbbell Set", "Kashmir Willow Cricket Bat",
        "Insulated Water Bottle", "Cycling Gloves", "Resistance Band Kit",
        "Football Match Ball", "Skipping Rope Pro", "Gym Duffel Bag",
        "Badminton Racket Set",
    ],
    "Grocery": [
        "Aged Basmati Rice 5kg", "Cold-Pressed Groundnut Oil", "Garam Masala Combo",
        "Himalayan Green Tea", "Premium Dry Fruits Pack", "Organic Toor Dal 2kg",
        "Whole Wheat Atta 10kg", "Filter Coffee Powder", "Honey 500g",
        "Millet Snack Mix",
    ],
}
VARIANTS = ["Classic", "Pro"]

CITY_STATE = [
    ("Mumbai", "Maharashtra", .14), ("Delhi", "Delhi", .12),
    ("Bengaluru", "Karnataka", .11), ("Hyderabad", "Telangana", .08),
    ("Pune", "Maharashtra", .07), ("Chennai", "Tamil Nadu", .06),
    ("Kolkata", "West Bengal", .05), ("Jaipur", "Rajasthan", .05),
    ("Ahmedabad", "Gujarat", .05), ("Lucknow", "Uttar Pradesh", .04),
    ("Chandigarh", "Punjab", .03), ("Indore", "Madhya Pradesh", .03),
    ("Kochi", "Kerala", .03), ("Coimbatore", "Tamil Nadu", .03),
    ("Surat", "Gujarat", .03), ("Patna", "Bihar", .02),
    ("Bhopal", "Madhya Pradesh", .02), ("Nagpur", "Maharashtra", .02),
    ("Visakhapatnam", "Andhra Pradesh", .02), ("Guwahati", "Assam", .02),
]
CITY_NAMES = [c[0] for c in CITY_STATE]
CITY_STATES = [c[1] for c in CITY_STATE]
CITY_W = np.array([c[2] for c in CITY_STATE], dtype=float)
CITY_W /= CITY_W.sum()

DEVICES = ["Mobile", "Desktop", "Tablet"]
DEVICE_P = np.array([.60, .30, .10])
DEVICE_HOUR_W = {
    "Mobile":  [0.6, .3, .2, .15, .2, .35, .8, 1.4, 2.0, 2.6, 3.0, 3.2,
                3.5, 3.4, 3.1, 2.9, 3.0, 3.4, 3.8, 4.2, 4.6, 4.4, 3.4, 1.8],
    "Desktop": [0.4, .2, .15, .1, .15, .3, .9, 1.6, 2.6, 3.4, 4.0, 4.2,
                4.0, 3.8, 3.7, 3.8, 3.5, 3.2, 3.0, 3.2, 3.4, 2.8, 1.8, .9],
    "Tablet":  [0.5, .25, .15, .1, .15, .3, .8, 1.4, 2.1, 2.8, 3.3, 3.5,
                3.4, 3.2, 3.1, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.1, 2.2, 1.1],
}
for d in DEVICES:
    arr = np.array(DEVICE_HOUR_W[d], dtype=float)
    DEVICE_HOUR_W[d] = arr / arr.sum()

SOURCE_ORDER = ["Organic Search", "Paid Search", "Social", "Email", "Direct", "Affiliate"]
SOURCE_P = {
    "Mobile":  {"Social": .30, "Paid Search": .20, "Organic Search": .25,
                "Direct": .12, "Email": .07, "Affiliate": .06},
    "Desktop": {"Organic Search": .30, "Paid Search": .22, "Direct": .20,
                "Email": .12, "Social": .08, "Affiliate": .08},
    "Tablet":  {"Organic Search": .28, "Paid Search": .22, "Direct": .18,
                "Email": .10, "Social": .14, "Affiliate": .08},
}
NEW_BY_SOURCE = {"Organic Search": .62, "Paid Search": .72, "Social": .82,
                 "Email": .35, "Direct": .45, "Affiliate": .65}
BROWSER_P = {
    "Mobile":  {"Chrome": .60, "Safari": .25, "Edge": .05, "Firefox": .03, "Other": .07},
    "Desktop": {"Chrome": .65, "Edge": .15, "Firefox": .12, "Safari": .05, "Other": .03},
    "Tablet":  {"Chrome": .58, "Safari": .28, "Edge": .04, "Firefox": .03, "Other": .07},
}

PAY_METHODS = ["UPI", "Card", "Netbanking", "Wallet", "COD"]
PAY_P = {
    "Mobile":  np.array([.55, .18, .05, .13, .09]),
    "Desktop": np.array([.28, .42, .15, .07, .08]),
    "Tablet":  np.array([.42, .28, .08, .12, .10]),
}
PAY_ORDER_MULT = {"UPI": 1.06, "Card": .94, "Netbanking": .88, "Wallet": .98, "COD": .99}

# Hour-of-day intent multipliers (index = hour 0..23)
HOUR_CART = np.array([.72, .65, .62, .60, .65, .75, .88, .95, 1.02, 1.08,
                      1.12, 1.12, 1.05, 1.02, 1.00, 1.02, 1.05, 1.06,
                      1.04, 1.00, .95, .90, .84, .78])
HOUR_CHECKOUT = np.array([.78, .70, .68, .65, .70, .80, .90, .97, 1.03, 1.08,
                          1.10, 1.10, 1.04, 1.02, 1.00, 1.02, 1.04, 1.04,
                          1.02, 1.00, .96, .92, .88, .82])
HOUR_SHIPPING = np.array([.86, .80, .78, .75, .80, .88, .95, 1.00, 1.04, 1.07,
                          1.09, 1.08, 1.03, 1.01, 1.00, 1.01, 1.03, 1.04,
                          1.02, 1.00, .97, .94, .91, .88])
HOUR_PAYMENT = np.array([.90, .86, .84, .82, .86, .92, .97, 1.00, 1.02, 1.04,
                         1.05, 1.04, 1.02, 1.00, 1.00, 1.00, 1.01, 1.02,
                         1.01, 1.00, .98, .96, .94, .92])
HOUR_ORDER = np.array([.94, .92, .90, .88, .90, .95, .98, 1.00, 1.01, 1.02,
                       1.03, 1.03, 1.01, 1.00, 1.00, 1.00, 1.00, 1.00,
                       1.00, 1.00, .99, .98, .97, .96])

MONTH_CART = np.array([1.00, .98, 1.01, 1.00, 1.00, .97, 1.00, 1.02, 1.04, 1.03, .97, .99])
MONTH_CHECKOUT = np.array([1.00, .98, 1.01, 1.00, 1.00, .97, 1.00, 1.02, 1.04, 1.03, .96, 1.00])
MONTH_SHIPPING = np.array([1.00, 1.00, 1.00, 1.00, 1.00, .99, 1.00, 1.00, 1.01, 1.00, .97, 1.00])
MONTH_PAYMENT = np.array([1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, .99, 1.00])
MONTH_ORDER = np.array([1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, .99, 1.00])

SOURCE_CART = {"Organic Search": 1.05, "Paid Search": 1.00, "Social": .82,
               "Email": 1.22, "Direct": 1.15, "Affiliate": .95}
SOURCE_CHECKOUT = {"Organic Search": 1.06, "Paid Search": 1.00, "Social": .88,
                   "Email": 1.15, "Direct": 1.12, "Affiliate": .96}
SOURCE_SHIPPING = {"Organic Search": 1.04, "Paid Search": 1.00, "Social": .93,
                   "Email": 1.08, "Direct": 1.05, "Affiliate": .98}
SOURCE_PAYMENT = {"Organic Search": 1.01, "Paid Search": 1.00, "Social": .97,
                  "Email": 1.03, "Direct": 1.02, "Affiliate": 1.00}
SOURCE_ORDER_MULT = {"Organic Search": 1.00, "Paid Search": 1.00, "Social": .98,
                     "Email": 1.01, "Direct": 1.01, "Affiliate": 1.00}

DEVICE_CART = {"Mobile": .92, "Desktop": 1.12, "Tablet": 1.00}
DEVICE_CHECKOUT = {"Mobile": .94, "Desktop": 1.08, "Tablet": 1.00}
DEVICE_SHIPPING = {"Mobile": .79, "Desktop": .89, "Tablet": .82}
DEVICE_PAYMENT = {"Mobile": .84, "Desktop": .91, "Tablet": .87}
DEVICE_ORDER = {"Mobile": .96, "Desktop": 1.00, "Tablet": .98}

CAT_CART = {"Fashion": 1.15, "Electronics": .95, "Beauty": 1.28,
            "Home & Kitchen": 1.02, "Sports": 1.05, "Grocery": 1.50}
CAT_CHECKOUT = {"Fashion": 1.05, "Electronics": .82, "Beauty": 1.08,
                "Home & Kitchen": .98, "Sports": 1.00, "Grocery": 1.18}
CAT_SHIPPING = {"Fashion": .98, "Electronics": .85, "Beauty": 1.04,
                "Home & Kitchen": .96, "Sports": 1.00, "Grocery": 1.08}
CAT_PAYMENT = {"Fashion": 1.00, "Electronics": .98, "Beauty": 1.00,
               "Home & Kitchen": 1.00, "Sports": 1.00, "Grocery": 1.02}
CAT_ORDER = {c: 1.00 for c in CATEGORIES}

VIS_CART = {0: .88, 1: 1.35}
VIS_CHECKOUT = {0: .92, 1: 1.16}
VIS_SHIPPING = {0: .94, 1: 1.07}
VIS_PAYMENT = {0: .98, 1: 1.03}
VIS_ORDER = {0: .97, 1: 1.03}

ABANDON_STAGE = {
    0: "Before product view",
    1: "Product page",
    2: "Cart",
    3: "Shipping / address form",
    4: "Payment method",
    5: "Payment authorization",
    6: "Purchased",
}

REASONS = {
    0: {"Just browsing": .42, "Price too high": .20, "Found a better option": .16,
        "Not ready to buy": .12, "Other": .10},
    1: {"Just browsing": .34, "Price too high": .24, "Found a better option": .18,
        "Delivery too slow": .08, "Not ready to buy": .10, "Other": .06},
    2: {"Extra shipping costs too high": .30, "Comparing prices elsewhere": .20,
        "Changed my mind": .16, "Waiting for a discount": .12,
        "Delivery too slow": .10, "Other": .12},
    3: {"Address form too long": .26, "Forced account creation": .24,
        "Delivery too slow": .16, "Extra shipping costs too high": .12,
        "Site error / page stuck": .08, "Other": .14},
    4: {"No preferred payment method": .26, "Security / trust concerns": .20,
        "Extra costs at payment": .16, "Payment page too slow": .14,
        "Changed my mind": .12, "Other": .12},
    5: {"Payment failed / OTP timeout": .42, "UPI request expired": .18,
        "Card declined": .14, "Security / trust concerns": .10,
        "Payment page too slow": .06, "Other": .10},
}
REASON_DEVICE_MULT = {
    3: {"Mobile": {"Address form too long": 1.35, "Forced account creation": 1.30,
                   "Delivery too slow": .85, "Site error / page stuck": 1.10},
        "Desktop": {"Address form too long": .60, "Forced account creation": .62,
                    "Delivery too slow": 1.30, "Security / trust concerns": 1.20},
        "Tablet": {"Address form too long": .95, "Forced account creation": .95}},
    4: {"Mobile": {"No preferred payment method": 1.20, "Payment page too slow": 1.15,
                   "Security / trust concerns": .85},
        "Desktop": {"No preferred payment method": .78, "Security / trust concerns": 1.35,
                    "Payment page too slow": .75},
        "Tablet": {"No preferred payment method": .95, "Security / trust concerns": 1.05}},
    5: {"Mobile": {"Payment failed / OTP timeout": 1.15, "UPI request expired": 1.25,
                   "Payment page too slow": 1.15},
        "Desktop": {"Payment failed / OTP timeout": .85, "UPI request expired": .65,
                    "Card declined": 1.25, "Security / trust concerns": 1.15},
        "Tablet": {"Payment failed / OTP timeout": .95, "UPI request expired": .90}},
}


def build_products(rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    for cat in CATEGORIES:
        median, (lo, hi) = CAT_MEDIAN[cat], CAT_RANGE[cat]
        for i in range(20):
            name = PRODUCT_NAMES[cat][i % len(PRODUCT_NAMES[cat])]
            variant = VARIANTS[i // len(PRODUCT_NAMES[cat])]
            price = median * np.exp(rng.normal(0, .34)) * (0.92 + .16 * (i // 10))
            price = int(np.clip(round(price / 10) * 10 - 1, lo, hi))
            rows.append({
                "product_id": f"P{CAT_CODE[cat]}{i + 1:03d}",
                "product_name": f"{name} - {variant}",
                "category": cat,
                "price": price,
                "rating": round(float(np.clip(rng.normal(4.1, .28), 3.2, 4.9)), 1),
                "stock": int(rng.integers(0, 500)),
            })
    return pd.DataFrame(rows)


def main() -> None:
    rng = np.random.default_rng(SEED)
    RAW.mkdir(parents=True, exist_ok=True)

    products = build_products(rng)
    products.to_csv(RAW / "products.csv", index=False)

    # ---- calendar weights ---------------------------------------------------
    days = pd.date_range(START, END, freq="D")
    n_days = len(days)
    dow_mult = np.array([.92, .95, .98, 1.00, 1.08, 1.16, 1.12])[days.dayofweek.values]
    month_mult = np.array([1.00, .98, 1.01, 1.00, 1.00, .97, 1.00,
                           1.03, 1.07, 1.10, 1.22, 1.16])[days.month.values - 1]
    festive = np.ones(n_days)
    festive[((days.month == 10) & (days.day <= 15))] *= 1.18
    festive[((days.month == 10) & (days.day >= 20)) | ((days.month == 11) & (days.day <= 5))] *= 1.35
    festive[((days.month == 11) & (days.day >= 24)) | ((days.month == 12) & (days.day <= 2))] *= 1.50
    festive[((days.month == 12) & (days.day >= 20))] *= 1.22
    trend = 1 + .24 * np.arange(n_days) / n_days
    day_w = trend * dow_mult * month_mult * festive * rng.uniform(.90, 1.10, n_days)
    day_w = day_w / day_w.sum()
    day_idx = rng.choice(n_days, size=N_SESSIONS, p=day_w)
    dates = days.values[day_idx]

    # ---- device, hour, source, browser -------------------------------------
    devices = rng.choice(DEVICES, size=N_SESSIONS, p=DEVICE_P)
    hours = np.zeros(N_SESSIONS, dtype=np.int8)
    for d in DEVICES:
        m = devices == d
        hours[m] = rng.choice(24, size=int(m.sum()), p=DEVICE_HOUR_W[d])
    minutes = rng.integers(0, 60, N_SESSIONS)
    seconds = rng.integers(0, 60, N_SESSIONS)
    session_ts = (pd.to_datetime(dates)
                  + pd.to_timedelta(hours.astype(int), unit="h")
                  + pd.to_timedelta(minutes.astype(int), unit="m")
                  + pd.to_timedelta(seconds.astype(int), unit="s"))

    # chronological order so session ids read in time order
    order = np.argsort(session_ts.values)
    session_ts = session_ts[order]
    devices = devices[order]
    hours = hours[order]

    sources = np.empty(N_SESSIONS, dtype=object)
    for d in DEVICES:
        m = devices == d
        p = np.array([SOURCE_P[d][s] for s in SOURCE_ORDER], dtype=float)
        sources[m] = rng.choice(SOURCE_ORDER, size=int(m.sum()), p=p / p.sum())

    browsers = np.empty(N_SESSIONS, dtype=object)
    for d in DEVICES:
        m = devices == d
        labels = list(BROWSER_P[d].keys())
        p = np.array(list(BROWSER_P[d].values()), dtype=float)
        browsers[m] = rng.choice(labels, size=int(m.sum()), p=p / p.sum())

    city_i = rng.choice(len(CITY_NAMES), size=N_SESSIONS, p=CITY_W)
    cities = np.array(CITY_NAMES, dtype=object)[city_i]
    states = np.array(CITY_STATES, dtype=object)[city_i]

    new_p = np.array([NEW_BY_SOURCE[s] for s in sources])
    is_new = (rng.random(N_SESSIONS) < new_p).astype(np.int8)

    # category mix depends on device
    cats = np.empty(N_SESSIONS, dtype=object)
    for d in DEVICES:
        m = devices == d
        w = np.array([CAT_BASE_WEIGHT[c] * CAT_DEVICE_MULT[d][c] for c in CATEGORIES])
        cats[m] = rng.choice(CATEGORIES, size=int(m.sum()), p=w / w.sum())

    months = pd.DatetimeIndex(session_ts).month.values
    month_idx = months - 1

    # ---- products viewed + potential cart ----------------------------------
    cat_idx = np.array([CATEGORIES.index(c) for c in cats])
    prod_offset = np.array([CATEGORIES.index(c) * 20 for c in CATEGORIES])
    prices_by_cat = products.groupby("category")["price"].apply(np.array).to_dict()
    product_prices = np.concatenate([prices_by_cat[c] for c in CATEGORIES])

    n_views = rng.choice([1, 2, 3, 4, 5], size=N_SESSIONS, p=[.42, .28, .17, .08, .05])
    prod_idx = np.empty((N_SESSIONS, MAX_VIEWS), dtype=np.int16)
    for c in range(len(CATEGORIES)):
        m = cat_idx == c
        k = int(m.sum())
        prod_idx[m] = prod_offset[c] + rng.integers(0, 20, size=(k, MAX_VIEWS))
    view_prices = product_prices[prod_idx]

    cart_items = rng.choice([1, 2, 3], size=N_SESSIONS, p=[.60, .28, .12])
    cart_items = np.minimum(cart_items, n_views)
    qty = np.ones((N_SESSIONS, 3), dtype=np.int8)
    qty[rng.random((N_SESSIONS, 3)) < .12] = 2
    item_mask = np.arange(3)[None, :] < cart_items[:, None]
    potential_cart = (view_prices[:, :3] * qty * item_mask).sum(axis=1)

    shipping_fee = np.where(potential_cart < 1499, 79, 0).astype(float)
    pod = np.array([4, 5, 3, 5, 4, 2], dtype=np.int8)[cat_idx]
    delivery_days = np.clip(pod + rng.integers(-1, 3, N_SESSIONS), 1, 9)

    # payment method is selected once the shopper reaches the payment step;
    # we still draw it for everyone (random) so order probability can use it.
    pay_method = np.empty(N_SESSIONS, dtype=object)
    for d in DEVICES:
        m = devices == d
        pay_method[m] = rng.choice(PAY_METHODS, size=int(m.sum()), p=PAY_P[d])

    # ---- funnel probabilities ----------------------------------------------
    src_cart = np.array([SOURCE_CART[s] for s in sources])
    src_checkout = np.array([SOURCE_CHECKOUT[s] for s in sources])
    src_ship = np.array([SOURCE_SHIPPING[s] for s in sources])
    src_pay = np.array([SOURCE_PAYMENT[s] for s in sources])
    src_order = np.array([SOURCE_ORDER_MULT[s] for s in sources])
    dev_cart = np.array([DEVICE_CART[d] for d in devices])
    dev_checkout = np.array([DEVICE_CHECKOUT[d] for d in devices])
    dev_ship = np.array([DEVICE_SHIPPING[d] for d in devices])
    dev_pay = np.array([DEVICE_PAYMENT[d] for d in devices])
    dev_order = np.array([DEVICE_ORDER[d] for d in devices])
    cat_cart = np.array([CAT_CART[c] for c in cats])
    cat_checkout = np.array([CAT_CHECKOUT[c] for c in cats])
    cat_ship = np.array([CAT_SHIPPING[c] for c in cats])
    cat_pay = np.array([CAT_PAYMENT[c] for c in cats])
    cat_order = np.array([CAT_ORDER[c] for c in cats])
    vis_cart = np.where(is_new == 0, VIS_CART[0], VIS_CART[1])
    vis_checkout = np.where(is_new == 0, VIS_CHECKOUT[0], VIS_CHECKOUT[1])
    vis_ship = np.where(is_new == 0, VIS_SHIPPING[0], VIS_SHIPPING[1])
    vis_pay = np.where(is_new == 0, VIS_PAYMENT[0], VIS_PAYMENT[1])
    vis_order = np.where(is_new == 0, VIS_ORDER[0], VIS_ORDER[1])
    pay_order_mult = np.array([PAY_ORDER_MULT[m] for m in pay_method])

    p_view = np.clip(.93 * np.where(is_new == 0, 1.02, .97)
                     * np.array([{"Social": .90, "Paid Search": .94, "Organic Search": .95,
                                  "Direct": .96, "Email": .97, "Affiliate": .93}[s] for s in sources]),
                     .80, .99)
    p_cart = np.clip(.12 * dev_cart * vis_cart * cat_cart * src_cart
                     * HOUR_CART[hours] * MONTH_CART[month_idx]
                     * np.where(shipping_fee > 0, .94, 1.0), .02, .45)
    p_checkout = np.clip(.52 * dev_checkout * vis_checkout * cat_checkout * src_checkout
                         * HOUR_CHECKOUT[hours] * MONTH_CHECKOUT[month_idx]
                         * np.where(shipping_fee > 0, .90, 1.0)
                         * np.where(potential_cart > 10_000, .92, np.where(potential_cart > 5_000, .95, 1.0)),
                         .05, .85)
    p_ship = np.clip(.79 * dev_ship * vis_ship * cat_ship * src_ship
                     * HOUR_SHIPPING[hours] * MONTH_SHIPPING[month_idx]
                     * np.where(shipping_fee > 0, .93, 1.0)
                     * np.where(potential_cart > 10_000, .90, np.where(potential_cart > 5_000, .95, 1.0)),
                     .10, .95)
    p_pay = np.clip(.84 * dev_pay * vis_pay * cat_pay * src_pay
                    * HOUR_PAYMENT[hours] * MONTH_PAYMENT[month_idx]
                    * np.where(potential_cart > 10_000, .97, 1.0), .20, .97)
    p_order = np.clip(.95 * dev_order * vis_order * cat_order * src_order
                      * HOUR_ORDER[hours] * MONTH_ORDER[month_idx] * pay_order_mult,
                      .55, .99)

    # ---- simulate depth -----------------------------------------------------
    u = rng.random((N_SESSIONS, 6))
    depth = np.zeros(N_SESSIONS, dtype=np.int8)
    m = u[:, 0] < p_view
    depth[m] = 1
    m = (depth == 1) & (u[:, 1] < p_cart)
    depth[m] = 2
    m = (depth == 2) & (u[:, 2] < p_checkout)
    depth[m] = 3
    m = (depth == 3) & (u[:, 3] < p_ship)
    depth[m] = 4
    m = (depth == 4) & (u[:, 4] < p_pay)
    depth[m] = 5
    m = (depth == 5) & (u[:, 5] < p_order)
    depth[m] = 6

    cart_value = np.where(depth >= 2, potential_cart, 0.0)
    fee_final = np.where(depth >= 2, shipping_fee, 0.0)

    # ---- reasons and payment errors ---------------------------------------
    exit_reason = np.full(N_SESSIONS, "", dtype=object)
    for s in range(6):
        base = REASONS[s]
        labels = list(base.keys())
        for d in DEVICES:
            msk = (depth == s) & (devices == d)
            if not msk.any():
                continue
            mult = REASON_DEVICE_MULT.get(s, {}).get(d, {})
            w = np.array([base[r] * mult.get(r, 1.0) for r in labels], dtype=float)
            exit_reason[msk] = rng.choice(labels, size=int(msk.sum()), p=w / w.sum())
    no_answer = (rng.random(N_SESSIONS) < .18) & (depth < 6)
    exit_reason[no_answer] = "not_specified"

    payment_error = np.full(N_SESSIONS, "", dtype=object)
    error_map = {
        "UPI": [("UPI collect request expired", .60), ("UPI app error", .25), ("Insufficient funds", .15)],
        "Card": [("OTP timeout", .40), ("Card declined", .35), ("3DS page error", .15), ("Insufficient funds", .10)],
        "Netbanking": [("Bank page timeout", .50), ("Login failed", .30), ("Session expired", .20)],
        "Wallet": [("Wallet balance insufficient", .50), ("Wallet server error", .50)],
        "COD": [("Pincode not serviceable", .60), ("COD limit exceeded", .40)],
    }
    for method in PAY_METHODS:
        msk = (depth == 5) & (pay_method == method)
        if not msk.any():
            continue
        labels = [e[0] for e in error_map[method]]
        probs = np.array([e[1] for e in error_map[method]])
        payment_error[msk] = rng.choice(labels, size=int(msk.sum()), p=probs)

    attempts = np.ones(N_SESSIONS, dtype=np.int8)
    retry = (depth == 5)
    attempts[retry] = rng.choice([1, 2, 3], size=int(retry.sum()), p=[.25, .55, .20])
    retry_success = (depth == 6) & np.isin(pay_method, ["Card", "Netbanking"]) & (rng.random(N_SESSIONS) < .12)
    attempts[retry_success] = 2

    # ---- orders -------------------------------------------------------------
    conv_idx = np.flatnonzero(depth == 6)
    n_orders = len(conv_idx)
    order_ids = np.full(N_SESSIONS, "", dtype=object)
    order_ids[conv_idx] = [f"O{i + 1:07d}" for i in range(n_orders)]

    order_ts_offsets = (35 + n_views * 45 + cart_items * 12
                        + 30 + 30 + 30 + 10
                        + rng.integers(5, 60, N_SESSIONS))
    order_ts = session_ts[conv_idx] + pd.to_timedelta(order_ts_offsets[conv_idx], unit="s")
    discount_pct = rng.choice([0.0, .05, .10], size=n_orders, p=[.55, .30, .15])
    order_value = np.round((cart_value[conv_idx] + fee_final[conv_idx])
                           * (1 - discount_pct), 2)
    discount_amt = np.round((cart_value[conv_idx] + fee_final[conv_idx]) - order_value, 2)
    statuses = rng.choice(["Delivered", "Shipped", "Returned", "Cancelled"],
                          size=n_orders, p=[.90, .06, .02, .02])

    orders = pd.DataFrame({
        "order_id": order_ids[conv_idx],
        "session_id": np.array([f"S{i + 1:07d}" for i in range(N_SESSIONS)], dtype=object)[conv_idx],
        "order_timestamp": pd.Series(order_ts).dt.strftime("%Y-%m-%d %H:%M:%S"),
        "order_value": order_value,
        "item_count": cart_items[conv_idx],
        "payment_method": pay_method[conv_idx],
        "shipping_fee": np.round(fee_final[conv_idx], 2),
        "discount_amount": discount_amt,
        "city": cities[conv_idx],
        "state": states[conv_idx],
        "device_type": devices[conv_idx],
        "primary_category": cats[conv_idx],
        "is_first_order": is_new[conv_idx],
        "order_status": statuses,
    })

    # ---- sessions -----------------------------------------------------------
    session_ids = np.array([f"S{i + 1:07d}" for i in range(N_SESSIONS)], dtype=object)
    visitor_ids = np.array([f"V{v:06d}" for v in rng.integers(1, 250_001, N_SESSIONS)], dtype=object)
    landing = np.empty(N_SESSIONS, dtype=object)
    for s in SOURCE_ORDER:
        msk = sources == s
        w = {"Social": [.10, .60, .30], "Paid Search": [.15, .30, .55],
             "Organic Search": [.40, .40, .20], "Direct": [.50, .30, .20],
             "Email": [.15, .35, .50], "Affiliate": [.10, .25, .65]}[s]
        choice = rng.choice(["home", "category", "product"], size=int(msk.sum()), p=w)
        landing[msk] = [f"/{c}" if c != "product" else "/product"
                        for c in choice]

    sessions = pd.DataFrame({
        "session_id": session_ids,
        "visitor_id": visitor_ids,
        "session_start": pd.Series(session_ts).dt.strftime("%Y-%m-%d %H:%M:%S"),
        "device_type": devices,
        "browser": browsers,
        "traffic_source": sources,
        "city": cities,
        "state": states,
        "is_new_visitor": is_new,
        "primary_category": cats,
        "landing_page": landing,
        "cart_value": np.round(cart_value, 2),
        "shipping_fee": np.round(fee_final, 2),
        "delivery_days_estimate": delivery_days,
        "payment_method": np.where(depth >= 5, pay_method, ""),
        "payment_attempts": np.where(depth >= 5, attempts, 0),
        "payment_error": np.where(depth == 5, payment_error, ""),
        "exit_stage": [ABANDON_STAGE[int(d)] for d in depth],
        "exit_reason": np.where(depth == 6, "", exit_reason),
        "order_id": order_ids,
    })

    # ---- events -------------------------------------------------------------
    frames = []

    # step 0 - all sessions
    frames.append(pd.DataFrame({
        "session_id": session_ids,
        "event_timestamp": session_ts,
        "event_name": "session_start",
        "step_index": 0,
        "product_id": "",
        "category": "",
        "price": np.nan,
        "quantity": np.nan,
    }))

    # step 1 - product views (1..5 per viewing session)
    def expand(mask: np.ndarray, counts: np.ndarray):
        idx = np.flatnonzero(mask)
        reps = counts[idx]
        out_idx = np.repeat(idx, reps)
        starts = np.cumsum(reps) - reps
        within = np.arange(int(reps.sum())) - np.repeat(starts, reps)
        return out_idx, within

    view_idx, view_pos = expand(depth >= 1, n_views)
    view_prod = prod_idx[view_idx, view_pos]
    view_ts = (session_ts[view_idx]
               + pd.to_timedelta(15 + view_pos * 45 + rng.integers(0, 20, len(view_idx)), unit="s"))
    frames.append(pd.DataFrame({
        "session_id": session_ids[view_idx],
        "event_timestamp": view_ts,
        "event_name": "product_view",
        "step_index": 1,
        "product_id": products["product_id"].values[view_prod],
        "category": cats[view_idx],
        "price": products["price"].values[view_prod],
        "quantity": np.nan,
    }))

    # step 2 - add to cart (1..3 cart items)
    cart_idx, item_pos = expand(depth >= 2, cart_items)
    cart_prod = prod_idx[cart_idx, item_pos]
    cart_ts = (session_ts[cart_idx]
               + pd.to_timedelta(25 + n_views[cart_idx] * 45 + 20 + item_pos * 12
                                 + rng.integers(0, 10, len(cart_idx)), unit="s"))
    frames.append(pd.DataFrame({
        "session_id": session_ids[cart_idx],
        "event_timestamp": cart_ts,
        "event_name": "add_to_cart",
        "step_index": 2,
        "product_id": products["product_id"].values[cart_prod],
        "category": cats[cart_idx],
        "price": products["price"].values[cart_prod],
        "quantity": qty[cart_idx, item_pos],
    }))

    # cumulative session offsets for the remaining single events
    off2 = 25 + n_views * 45 + 20 + cart_items * 12
    off3 = off2 + 30 + rng.integers(5, 60, N_SESSIONS)
    off4 = off3 + 30 + rng.integers(20, 180, N_SESSIONS)
    off5 = off4 + 30 + rng.integers(20, 180, N_SESSIONS)
    off6 = off5 + 10 + rng.integers(5, 60, N_SESSIONS)

    for step, off, name in [
        (3, off3, "checkout_start"),
        (4, off4, "shipping_details"),
        (5, off5, "payment_details"),
        (6, off6, "order_placed"),
    ]:
        idx = np.flatnonzero(depth >= step)
        frames.append(pd.DataFrame({
            "session_id": session_ids[idx],
            "event_timestamp": session_ts[idx]
            + pd.to_timedelta(off[idx], unit="s"),
            "event_name": name,
            "step_index": step,
            "product_id": "",
            "category": cats[idx] if step <= 3 else "",
            "price": np.nan,
            "quantity": np.nan,
        }))

    events = pd.concat(frames, ignore_index=True)
    events = events.sort_values(["session_id", "event_timestamp"]).reset_index(drop=True)
    events["event_id"] = [f"E{i + 1:08d}" for i in range(len(events))]

    # ---- inject realistic messiness ----------------------------------------
    n_ev = len(events)
    # event name variants (2.5%)
    variant_mask = rng.random(n_ev) < .025
    named = events.loc[variant_mask, "event_name"].str.replace("_", " ", regex=False).str.title()
    events.loc[variant_mask, "event_name"] = named
    # wrong raw step_index (0.2%) - ETL must derive it from event_name
    step_mask = rng.random(n_ev) < .002
    events.loc[step_mask, "step_index"] = rng.integers(0, 7, int(step_mask.sum()))
    # bad prices (0.3%)
    bad_price = rng.random(n_ev) < .003
    bad_price &= events["event_name"].str.contains("view|cart|View|Cart", case=False, regex=True)
    events.loc[bad_price, "price"] = -events.loc[bad_price, "price"]
    miss_price = rng.random(n_ev) < .002
    events.loc[miss_price, "price"] = np.nan
    # invalid timestamps (0.03%)
    events["event_timestamp"] = events["event_timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    bad_ts = rng.random(n_ev) < .0003
    events.loc[bad_ts, "event_timestamp"] = "not-a-date"
    # duplicate events (0.4%) with the same event_id
    dup_events = events.sample(frac=.004, random_state=SEED)
    events = pd.concat([events, dup_events], ignore_index=True)
    events = events.sample(frac=1, random_state=SEED + 1).reset_index(drop=True)

    # ---- session messiness --------------------------------------------------
    def mess_strings(series: pd.Series, frac: float) -> pd.Series:
        s = series.astype(object).copy()
        idx = rng.choice(len(s), size=int(len(s) * frac), replace=False)
        for i in idx:
            val = str(s.iloc[i])
            s.iloc[i] = rng.choice([val.upper(), val.lower(), f" {val} "])
        return s

    sessions["device_type"] = mess_strings(sessions["device_type"], .03)
    sessions["primary_category"] = mess_strings(sessions["primary_category"], .03)
    sessions["traffic_source"] = mess_strings(sessions["traffic_source"], .02)
    sessions["city"] = mess_strings(sessions["city"], .01)
    miss_dev = rng.random(len(sessions)) < .002
    sessions.loc[miss_dev, "device_type"] = np.nan
    bad_cart = (rng.random(len(sessions)) < .0005) & (sessions["cart_value"] > 0)
    sessions.loc[bad_cart, "cart_value"] = -1
    miss_reason = (rng.random(len(sessions)) < .18) & (sessions["exit_stage"] != "Purchased")
    sessions.loc[miss_reason, "exit_reason"] = np.nan
    sessions = pd.concat([sessions, sessions.sample(frac=.002, random_state=SEED + 2)], ignore_index=True)

    # order messiness
    orders = pd.concat([orders, orders.sample(frac=.003, random_state=SEED + 3)], ignore_index=True)
    orders["device_type"] = mess_strings(orders["device_type"], .02)
    orders.loc[rng.random(len(orders)) < .001, "payment_method"] = np.nan

    # ---- write --------------------------------------------------------------
    sessions.to_csv(RAW / "sessions_raw.csv", index=False)
    events.to_csv(RAW / "events_raw.csv", index=False)
    orders.to_csv(RAW / "orders_raw.csv", index=False)

    # ---- console summary ----------------------------------------------------
    conv = (depth == 6).mean() * 100
    cart_rate = (depth >= 2).mean() * 100
    cart_abandon = (1 - (depth == 6).sum() / max((depth >= 2).sum(), 1)) * 100
    print("== generated ==")
    print(f"sessions      : {N_SESSIONS:,}")
    print(f"events        : {len(events):,}")
    print(f"orders        : {n_orders:,}")
    print(f"products      : {len(products):,}")
    print(f"conversion    : {conv:.2f}%")
    print(f"cart rate     : {cart_rate:.2f}%")
    print(f"cart abandon  : {cart_abandon:.2f}%")
    print(f"revenue       : INR {order_value.sum():,.0f}")
    print(f"raw files     : {RAW}")


if __name__ == "__main__":
    main()
