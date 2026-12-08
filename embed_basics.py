"""Chapter 2: turn text into vectors and compare meanings.  Run: python embed_basics.py
Chapter 7: embed() now goes through llm_client, so it works with Ollama or a hosted API.
"""
import math

from llm_client import embed  # noqa: F401  (rag_ingest and rag_retrieve import it from here)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """1.0 = same direction (same meaning), 0 = unrelated."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b)


if __name__ == "__main__":
    sentences = [
        "My card was charged twice for one purchase.",
        "I see a duplicate debit on my credit card.",
        "What is the interest rate on a fixed deposit?",
    ]
    vectors = embed(sentences)
    print(f"Each sentence became {len(vectors[0])} numbers. First five: {vectors[0][:5]}")

    print("Similarity 1 vs 2 (same meaning):", round(cosine_similarity(vectors[0], vectors[1]), 3))
    print("Similarity 1 vs 3 (different):   ", round(cosine_similarity(vectors[0], vectors[2]), 3))
