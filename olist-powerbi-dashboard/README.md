# Olist Sales & Delivery KPI Dashboard (Power BI)

**Goal:** Track sales KPIs for an online marketplace, flag unusual months automatically, and show how delivery delays hurt customer reviews.

**Dataset:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle). Amounts in Brazilian reais (R$). Period used: Jan 2017 - Aug 2018.

**Tools:** Python (Pandas) for data preparation, Power BI (DAX) for the dashboard

## Key findings
- **R$ 15.4M** delivered revenue, ~96K delivered orders, average order value **R$ 159.81**, average review **4.16**
- **8.1%** of orders arrived late, and the review score drops sharply with delay: **4.29** (on time) -> 3.29 (1-3 days late) -> 2.11 (4-7 days) -> **1.70** (8+ days late)
- KPI alert flags months where revenue moves more than 30% from the previous 3-month average: Apr 2017, May 2017 and **Nov 2017** (Black Friday peak)
- **Sao Paulo (SP)** gives 37% of revenue; late delivery is worst in **AL (23.9%)** and **MA (19.7%)**, versus 5.9% in SP
- Only ~0.5% of customers order again in the month after their first purchase

![KPI alerts](images/preview_kpi_alerts.png)
![Delay vs review](images/preview_delay_vs_review.png)
![Late % by state](images/preview_late_by_state.png)

> The images above are Python previews of the data. After you build the Power BI report, add your own dashboard screenshots in `images/` (see step 7).

## Files
| File | What it is |
|---|---|
| `prepare_powerbi_data.py` | Turns the raw Olist CSVs into 6 small CSVs for Power BI |
| `powerbi_data/*.csv` | Ready-to-load files (a few KB each, no big dataset needed) |
| `dax_measures.dax` | All DAX measures used |
| `Olist_Dashboard.pbix` | Your Power BI file (add after building) |

## Build the dashboard in Power BI (step by step)
1. Install **Power BI Desktop** (free, Microsoft Store, Windows only).
2. Open Power BI > **Home > Get data > Text/CSV**. Select each file in `powerbi_data/` one by one and click **Load**: `kpi_monthly`, `category_revenue`, `state_summary`, `delivery_vs_review`, `cohort_retention`, `order_status`.
3. Open **Data view** (left side) > click `kpi_monthly` > click `month_start` > in the top ribbon set **Data type = Date**. In `delivery_vs_review`, click `bucket` > **Column tools > Sort by column > sort_order**.
4. Go to **Report view**. For each line in `dax_measures.dax`: **Home > New measure**, paste it, press Enter.
5. **Page 1 "Overview":**
   - 5 **Card** visuals: Total Revenue, Total Orders, Avg Order Value, Late Delivery %, Avg Review Score
   - **Line chart:** X-axis `month_start` (click the arrow and choose `month_start`, not Date Hierarchy), Y-axis `revenue`
   - **Table:** columns `month_start`, `revenue`, `pct_vs_prev3_avg`; in the Filters pane put `alert` = **Unusual** (this is your KPI alert box). Title it "KPI Alerts: unusual months".
   - **Bar chart:** Y `category`, X `revenue`; Filters pane > category > Filter type **Top N** = 10 by `revenue`
   - **Slicer** on `month_start` (Between)
6. **Page 2 "Delivery & Retention":**
   - **Column chart:** X `bucket`, Y `avg_review` (delivery delay vs review score)
   - **Bar chart:** Y `customer_state`, X measure `State Late %`; Filters pane > `orders` is greater than 1000, then Top N = 10 by State Late %
   - **Matrix:** Rows `cohort`, Columns `month_number`, Values `retention_pct`; Format > Cell elements > Background colour (colour scale) for a heatmap
7. Press **Windows + Shift + S** to take a screenshot of each page and save in `images/` as `powerbi_page1.png` and `powerbi_page2.png`. Then add them to this README (GitHub: Edit README > drag the image in).
8. **File > Save as** `Olist_Dashboard.pbix` and upload it to this repo.

## Re-create the CSVs yourself (optional)
```
pip install pandas
python prepare_powerbi_data.py --data-dir data
```
(`data/` = folder with the Olist CSVs downloaded from Kaggle)

## Method notes
- Only delivered orders are used; revenue = sum of payments per order
- Late = delivered after the estimated delivery date
- Months before Jan 2017 and after Aug 2018 are excluded (very few orders)
- "Unusual" month = revenue differs by more than 30% from the average of the previous 3 months
