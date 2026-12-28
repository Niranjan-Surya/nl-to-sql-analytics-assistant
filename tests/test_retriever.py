import numpy as np

from retriever import retrieve_context


def fake_embed(texts):
    return np.array([
        [1.0, 1.0 if "Repeat customers" in t or t.startswith("search_query") else 0.0]
        for t in texts
    ])


def test_returns_closest_doc():
    context = retrieve_context("q", k=1, embed_fn=fake_embed)
    assert "Repeat customers" in context
