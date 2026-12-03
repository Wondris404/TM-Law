import random
import re

from tm_law.rag import document_excerpt


def reference_excerpt(text: str, query: str, budget: int) -> str:
    """Original stable sorting behavior, kept as a regression oracle."""
    terms = set(re.findall(r"\w{3,}", query.casefold()))
    segments = [text[i : i + 750] for i in range(0, len(text), 650)]
    ranked = sorted(
        enumerate(segments),
        key=lambda pair: -len(terms.intersection(re.findall(r"\w{3,}", pair[1].casefold()))),
    )
    selected = sorted(ranked[: max(1, budget // 700)])
    return "\n[…]\n".join(segment for _, segment in selected)[:budget]


def test_document_excerpt_preserves_ranking_and_ties():
    rng = random.Random(47)
    words = ["dôkaz", "zmluva", "súd", "povinnosť", "§ 47", "Ä", "ABC", "text", "dôkazy"]
    for _ in range(100):
        text = " ".join(rng.choices(words, k=rng.randrange(2000)))
        query = " ".join(rng.choices(words, k=rng.randrange(10)))
        budget = rng.choice([0, 1, 699, 700, 1400, 2100, 8000, 100000])
        assert document_excerpt(text, query, budget) == reference_excerpt(text, query, budget)


def test_document_excerpt_preserves_boundary_cases():
    for text in ("", "a" * 649, "a" * 650, "a" * 651, "a" * 750, "a" * 751):
        for budget in (0, 1, 700, 1400, 10000):
            assert document_excerpt(text, "slovo", budget) == reference_excerpt(
                text, "slovo", budget
            )
