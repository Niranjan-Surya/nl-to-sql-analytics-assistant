import csv
from datetime import datetime
from pathlib import Path

import plotly.express as px
import streamlit as st

from agent import run_agent

LOG = Path(__file__).parent / "logs" / "queries.csv"


def log(question, out):
    LOG.parent.mkdir(exist_ok=True)
    new = not LOG.exists()
    with LOG.open("a", newline="") as f:
        writer = csv.writer(f)
        if new:
            writer.writerow(["time", "question", "sql", "attempts", "seconds", "error"])
        writer.writerow([datetime.now().isoformat(timespec="seconds"), question,
                         out["sql"], out["attempts"], round(out["seconds"], 2), out["error"]])


st.title("Olist Analytics Assistant")
st.caption("Local model: qwen2.5-coder:7b. Answers can be wrong, so check the SQL.")
question = st.text_input("Ask a business question")

if st.button("Run") and question.strip():
    with st.spinner("Writing and running SQL..."):
        out = run_agent(question, use_retrieval=True)
    log(question, out)
    st.code(out["sql"], language="sql", wrap_lines=True)
    st.write(f"Attempts: {out['attempts']} | Time: {out['seconds']:.1f}s")
    if out["error"]:
        st.error(out["error"])
    else:
        df = out["result"]
        st.dataframe(df)
        numbers = df.select_dtypes("number").columns
        labels = [c for c in df.columns if c not in numbers]
        if len(df) > 1 and len(numbers) and labels:
            x = labels[0]
            draw = px.line if "month" in x.lower() else px.bar
            st.plotly_chart(draw(df.head(50), x=x, y=numbers[0]))
