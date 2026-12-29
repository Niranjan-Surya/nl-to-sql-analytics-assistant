# AI-Powered E-commerce Analytics Platform

An AI-powered e-commerce analytics platform that converts natural-language business questions into SQL queries and delivers data-driven business insights.

Built using a locally hosted Large Language Model (LLM), Retrieval-Augmented Generation (RAG), Python and Streamlit.

## Features

- **Natural Language to SQL:** Convert business questions into SQLite queries using Qwen2.5-Coder 7B.
- **Local LLM:** Run inference locally through Ollama.
- **RAG:** Retrieve relevant database context and SQL examples.
- **Agent Retry Mechanism:** Retry failed SQL queries using execution error feedback.
- **SQL Validation:** Validate generated SQL using SQLGlot.
- **Read-only Database Access:** Execute queries against SQLite in read-only mode.
- **Interactive Dashboard:** Explore results through tables, charts and CSV downloads.
- **Benchmark Evaluation:** Compare Basic, Agent and Agent + RAG approaches.

## Technology Stack

| Category | Technologies |
|---|---|
| Language | Python |
| LLM | Qwen2.5-Coder 7B |
| Local inference | Ollama |
| Embeddings | Nomic Embed Text |
| Retrieval | RAG, NumPy |
| Database | SQLite |
| SQL validation | SQLGlot |
| Dashboard | Streamlit |
| Visualisation | Plotly |
| Data processing | Pandas |
| Testing | Pytest |

## Architecture

1. User submits a natural-language question.
2. The retrieval component finds relevant database context and SQL examples.
3. Qwen2.5-Coder generates a SQL query.
4. SQLGlot validates the generated query.
5. The agent executes the query against the SQLite database in read-only mode.
6. If execution fails, the agent uses error feedback to retry.
7. The dashboard displays query results, charts and CSV downloads.

## Benchmark Results

Evaluated using 25 predefined business questions and reference SQL queries. Generated query results were compared against reference result sets.

| Approach | Correct | Accuracy | Average time |
|---|---:|---:|---:|
| Basic prompt | 19/25 | 76% | 1.70 sec |
| Agent loop | 20/25 | 80% | 2.07 sec |
| Agent + RAG | 23/25 | **92%** | 2.21 sec |

**Key observation:** Agent + RAG achieved the highest accuracy in this benchmark, improving results by 16 percentage points over the Basic approach.

These results represent one local benchmark run and do not guarantee accuracy on unseen questions.

## Dataset

This project uses the Brazilian E-Commerce Public Dataset by Olist.

Dataset: [Olist Brazilian E-Commerce Dataset – Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

The database contains customer, order, payment, product, seller and review information.

The dataset is not included in this repository. Download the CSV files and place them inside the `data/` directory before running the data-loading script.

Refer to the Kaggle dataset page for its licensing terms.

## Installation and Setup

### Prerequisites

- Python
- Ollama
- Git
- Olist dataset CSV files

### 1. Clone the repository

```bash
git clone https://github.com/Niranjan-Surya/nl-to-sql-analytics-assistant.git
cd nl-to-sql-analytics-assistant
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Download the required models

```bash
ollama pull qwen2.5-coder:7b
ollama pull nomic-embed-text
```

Ensure Ollama is running locally.

### 5. Prepare the database

Download the Olist dataset, place its CSV files inside `data/`, and run:

```bash
python load_data.py
```

### 6. Launch the dashboard

```bash
streamlit run dashboard_v2.py
```

Open [http://localhost:8501](http://localhost:8501).

## Running Tests

Run the automated test suite:

```bash
python -m pytest -v --tb=short
```

Latest test result: **18 tests passed.**

Run the benchmark:

```bash
python evaluate.py
```

## Docker Deployment

Build the Docker image:

```bash
docker build -t ecommerce-analytics-platform .
```

Ensure Ollama is running on the host machine and both required models have been downloaded.

Run the container:

```bash
docker run --rm -p 8501:8501 -v "$PWD/data:/app/data:ro" ecommerce-analytics-platform
```

Open [http://localhost:8501](http://localhost:8501).

## Limitations

- Generated SQL can execute successfully and still return incorrect results.
- Benchmark results are based on a limited set of 25 questions.
- The application currently runs locally and does not have a hosted public demo.
- Database coverage is limited to the historical Olist dataset.
- Complex joins and aggregation questions may require manual SQL verification.

## Future Improvements

- Improve SQL accuracy through additional retrieval examples.
- Add result-level validation and automated correction.
- Expand benchmark coverage with more complex analytical questions.
- Explore cloud deployment and additional database support.

## Author

**Niranjan Surya**

GitHub: [Niranjan-Surya](https://github.com/Niranjan-Surya)
