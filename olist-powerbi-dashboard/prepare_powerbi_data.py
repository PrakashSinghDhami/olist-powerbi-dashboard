"""Prepare small, Power BI-ready CSV files from the Olist Brazilian E-Commerce dataset.
Usage:  python prepare_powerbi_data.py --data-dir data
Input : Olist CSV files inside the data/ folder (download from Kaggle, free)
Output: CSV files inside powerbi_data/ (a few KB each) -> load these into Power BI
"""
import argparse, os
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--data-dir", default="data")
args = ap.parse_args()
D = lambda f: os.path.join(args.data_dir, f)
OUT = "powerbi_data"; os.makedirs(OUT, exist_ok=True)

orders = pd.read_csv(D("olist_orders_dataset.csv"), parse_dates=[
    "order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"])
cust = pd.read_csv(D("olist_customers_dataset.csv"), usecols=["customer_id", "customer_unique_id", "customer_state"])
pay = pd.read_csv(D("olist_order_payments_dataset.csv")).groupby("order_id", as_index=False)["payment_value"].sum()
rev = pd.read_csv(D("olist_order_reviews_dataset.csv")).groupby("order_id", as_index=False)["review_score"].mean()
items = pd.read_csv(D("olist_order_items_dataset.csv"), usecols=["order_id", "product_id", "price"])
prod = pd.read_csv(D("olist_products_dataset.csv"), usecols=["product_id", "product_category_name"])
trans = pd.read_csv(D("product_category_name_translation.csv"))

orders["month"] = orders["order_purchase_timestamp"].dt.to_period("M")
df = (orders.merge(cust, on="customer_id").merge(pay, on="order_id", how="left").merge(rev, on="order_id", how="left"))
dl = df[df.order_status == "delivered"].copy()
dl["has_delivery_date"] = dl["order_delivered_customer_date"].notna()
dl["late"] = (dl["order_delivered_customer_date"] > dl["order_estimated_delivery_date"]) & dl["has_delivery_date"]

# ---------- 1. Monthly KPIs with unusual-month alert ----------
m = dl.groupby("month").agg(
    revenue=("payment_value", "sum"), orders=("order_id", "nunique"),
    delivered_known=("has_delivery_date", "sum"), late_orders=("late", "sum"),
    review_sum=("review_score", "sum"), review_n=("review_score", "count")).reset_index()
m = m[(m.month >= "2017-01") & (m.month <= "2018-08")].copy()   # 2016 and Sep-Oct 2018 are too small/incomplete
m["aov"] = (m.revenue / m.orders).round(2)
m["avg_review"] = (m.review_sum / m.review_n).round(2)
m["late_pct"] = (100 * m.late_orders / m.delivered_known).round(2)
m["mom_pct"] = (100 * m.revenue.pct_change()).round(1)
prev3 = m.revenue.shift(1).rolling(3).mean()
m["pct_vs_prev3_avg"] = (100 * (m.revenue - prev3) / prev3).round(1)
m["alert"] = m.pct_vs_prev3_avg.abs().gt(30).map({True: "Unusual", False: "Normal"})
m["month_start"] = m.month.dt.to_timestamp().dt.date
m["revenue"] = m.revenue.round(2)
m.drop(columns="month").to_csv(f"{OUT}/kpi_monthly.csv", index=False)

# ---------- 2. Category revenue ----------
c = items.merge(prod, on="product_id").merge(trans, on="product_category_name", how="left")
c["category"] = c["product_category_name_english"].fillna(c["product_category_name"]).fillna("unknown")
cat = c.groupby("category").agg(revenue=("price", "sum"), orders=("order_id", "nunique")).reset_index()
cat["share_pct"] = (100 * cat.revenue / cat.revenue.sum()).round(2)
cat["revenue"] = cat.revenue.round(2)
cat.sort_values("revenue", ascending=False).to_csv(f"{OUT}/category_revenue.csv", index=False)

# ---------- 3. State summary ----------
s = dl.groupby("customer_state").agg(
    revenue=("payment_value", "sum"), orders=("order_id", "nunique"),
    delivered_known=("has_delivery_date", "sum"), late_orders=("late", "sum"),
    review_sum=("review_score", "sum"), review_n=("review_score", "count")).reset_index()
s["avg_review"] = (s.review_sum / s.review_n).round(2)
s["late_pct"] = (100 * s.late_orders / s.delivered_known).round(2)
s["revenue"] = s.revenue.round(2)
s.sort_values("revenue", ascending=False).to_csv(f"{OUT}/state_summary.csv", index=False)

# ---------- 4. Delivery delay buckets vs review ----------
k = dl[dl.has_delivery_date & dl.review_score.notna()].copy()
days = (k.order_delivered_customer_date - k.order_estimated_delivery_date).dt.days
k["bucket"] = pd.cut(days, [-1000, 0, 3, 7, 1000], labels=["On time / early", "1-3 days late", "4-7 days late", "8+ days late"])
b = k.groupby("bucket", observed=True).agg(orders=("order_id", "nunique"), avg_review=("review_score", "mean")).reset_index()
b["avg_review"] = b.avg_review.round(2); b["sort_order"] = range(1, len(b) + 1)
b.to_csv(f"{OUT}/delivery_vs_review.csv", index=False)

# ---------- 5. Monthly cohort retention (cohorts Jan 2017 - Feb 2018) ----------
oc = orders.merge(cust, on="customer_id")[["customer_unique_id", "month"]].drop_duplicates()
oc["cohort"] = oc.groupby("customer_unique_id")["month"].transform("min")
oc["month_number"] = (oc.month - oc.cohort).apply(lambda x: x.n)
size = oc[oc.month_number == 0].groupby("cohort")["customer_unique_id"].nunique().rename("cohort_users")
ret = oc[oc.month_number.between(0, 6)].groupby(["cohort", "month_number"])["customer_unique_id"].nunique().rename("active_users").reset_index()
ret = ret.merge(size, on="cohort")
ret["retention_pct"] = (100 * ret.active_users / ret.cohort_users).round(2)
ret = ret[(ret.cohort >= "2017-01") & (ret.cohort <= "2018-02")]
ret["cohort"] = ret.cohort.astype(str)
ret.to_csv(f"{OUT}/cohort_retention.csv", index=False)

# ---------- 6. Order status ----------
st = orders.groupby("order_status").size().rename("orders").reset_index()
st["pct"] = (100 * st.orders / st.orders.sum()).round(2)
st.sort_values("orders", ascending=False).to_csv(f"{OUT}/order_status.csv", index=False)

print("Saved in /powerbi_data:", sorted(os.listdir(OUT)))
print("Unusual months:", m[m.alert == "Unusual"][["month_start", "revenue", "pct_vs_prev3_avg"]].to_string(index=False))
