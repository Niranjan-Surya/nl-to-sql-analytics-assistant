import ollama

PROVIDER = "ollama"
MODEL = "qwen2.5-coder:7b"


def generate(system, question):
    if PROVIDER == "ollama":
        response = ollama.chat(
            model=MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": question},
            ],
            options={"temperature": 0, "num_ctx": 4096},
        )
        return response["message"]["content"]
    raise ValueError(f"Unknown provider: {PROVIDER}")
