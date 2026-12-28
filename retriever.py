import numpy as np
import ollama

DOCS = [
    "orders: one row per order, with status and purchase, delivery and estimated delivery dates.",
    "customers: customer_id is per order; use customer_unique_id to count real people.",
    "order_items: one row per item, with price and freight_value. Join on order_id.",
    "order_payments: several rows per order possible; payment_type and payment_value.",
    "order_reviews: review_score from 1 to 5, linked by order_id.",
    "products and product_category_name_translation: join on product_category_name for English names.",
    "Q: Monthly order count. SQL: SELECT strftime('%Y-%m', order_purchase_timestamp) AS month, COUNT(*) FROM orders GROUP BY month ORDER BY month",
    "Q: Average delivery days. SQL: SELECT AVG(julianday(order_delivered_customer_date) - julianday(order_purchase_timestamp)) FROM orders WHERE order_status = 'delivered'",
    "Q: Repeat customers. SQL: SELECT COUNT(*) FROM (SELECT c.customer_unique_id FROM orders o JOIN customers c ON c.customer_id = o.customer_id GROUP BY c.customer_unique_id HAVING COUNT(*) > 1)",
    "Q: Average review score by seller state. SQL: SELECT s.seller_state, AVG(r.review_score) FROM (SELECT DISTINCT order_id, seller_id FROM order_items) i JOIN sellers s ON s.seller_id = i.seller_id JOIN order_reviews r ON r.order_id = i.order_id GROUP BY s.seller_state",
]


def embed(texts):
    return np.array(ollama.embed(model="nomic-embed-text", input=texts)["embeddings"])


def retrieve_context(question, k=4, embed_fn=embed):
    docs = embed_fn(["search_document: " + d for d in DOCS])
    query = embed_fn(["search_query: " + question])[0]
    scores = docs @ query / (np.linalg.norm(docs, axis=1) * np.linalg.norm(query))
    return "\n\nFollow these notes and examples. If an example matches the question, reuse its joins and columns:\n" + "\n".join(DOCS[i] for i in np.argsort(scores)[::-1][:k])
