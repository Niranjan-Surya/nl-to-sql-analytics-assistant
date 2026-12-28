# Olist Analytics Assistant (natural language to SQL)

Ask a business question in English. A free local model (qwen2.5-coder:7b via Ollama) writes SQLite SQL, the app checks and runs it, and shows the SQL, a table and, where suitable, a chart.

![App screenshot](docs/app.png)

## Features
- Safety: one SELECT-style query only (sqlglot), read-only database, 30-second query limit
- Self-correcting loop: errors and a schema hint go back to the model (up to 3 attempts)
- Simple retrieval of schema notes and example queries (nomic-embed-text, cosine similarity)
- Query logging with latency, pytest tests and GitHub Actions CI

## Benchmark
25 questions, scored by comparing result sets with reference SQL. One run on a MacBook Air (M5, 16 GB).

| Variant | Correct | Avg. seconds | Avg. attempts |
|---|---|---|---|
| Basic prompt | 20/25 | 1.33 | 1.00 |
| Agent loop | 21/25 | 1.80 | 1.12 |
| Agent loop + retrieval | 21/25 | 1.77* | 1.04* |

*24 finished runs. One run stalled waiting for the model and counts as not correct.

The retry loop solved one extra question. Retrieval showed no accuracy gain. The sample is too small to treat a one-question difference as a real improvement.

## Error analysis
- Dates: "later calendar day" was answered by comparing full timestamps.
- Aggregation: average items per order was computed by averaging item ID numbers.
- Joins: wrong column or table references. A retry fixed one, but not the category review question.

## Limitations
- Queries can run without errors and still be wrong. Always check the SQL.
- "How many customers have placed more than one order?" returned 0 (correct: 2997), even with a matching example retrieved. It is not part of the benchmark.
- The category join drops products with no category or no English translation.
- Runs locally only; there is no hosted demo.

## Run it
Needs Python, Ollama and the [Olist dataset from Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (see that page for the data licence). Put the CSV files in `data/`.

```
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
ollama pull qwen2.5-coder:7b
ollama pull nomic-embed-text
python load_data.py
streamlit run app.py
```

Run the benchmark with `python evaluate.py`.

## Run with Docker
Tested with Docker Desktop on a Mac. Ollama runs on the Mac, outside the container. First pull both models and run `python load_data.py`.

```
docker build -t olist-assistant .
docker run --rm -p 8501:8501 -v "$PWD/data:/app/data:ro" olist-assistant
```

Then open http://localhost:8501
