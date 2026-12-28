import sqlite3
from pathlib import Path

import pandas as pd

OUT = Path("data/tableau")
OUT.mkdir(parents=True, exist_ok=True)
conn = sqlite3.connect("data/olist.db")

QUERIES = {
    "monthly_revenue": """
        SELECT strftime('%Y-%m-01', o.order_purchase_timestamp) AS month,
               COUNT(DISTINCT o.order_id) AS orders, ROUND(SUM(i.price), 2) AS revenue
        FROM orders o JOIN order_items i ON i.order_id = o.order_id
        WHERE o.order_status = 'delivered' GROUP BY 1 ORDER BY 1""",
    "category_revenue": """
        SELECT COALESCE(t.product_category_name_english, 'unknown') AS category,
               ROUND(SUM(i.price), 2) AS revenue
        FROM order_items i JOIN orders o ON o.order_id = i.order_id
        JOIN products p ON p.product_id = i.product_id
        LEFT JOIN product_category_name_translation t
          ON t.product_category_name = p.product_category_name
        WHERE o.order_status = 'delivered' GROUP BY 1 ORDER BY 2 DESC""",
    "state_orders": """
        SELECT c.customer_state AS state, COUNT(*) AS orders
        FROM orders o JOIN customers c ON c.customer_id = o.customer_id
        GROUP BY 1 ORDER BY 2 DESC""",
    "delivery_reviews": """
        SELECT CASE WHEN date(o.order_delivered_customer_date) > date(o.order_estimated_delivery_date)
                    THEN 'Late' ELSE 'On time or early' END AS delivery,
               COUNT(*) AS reviews, ROUND(AVG(r.review_score), 2) AS avg_score
        FROM orders o JOIN order_reviews r ON r.order_id = o.order_id
        WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
        GROUP BY 1""",
}

for name, sql in QUERIES.items():
    df = pd.read_sql_query(sql, conn)
    df.to_csv(OUT / f"{name}.csv", index=False)
    print(f"\n{name}: {len(df)} rows")
    print(df.head(5).to_string(index=False))
    if "revenue" in df:
        print("Total revenue:", round(df["revenue"].sum(), 2))
conn.close()
