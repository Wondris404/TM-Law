from datetime import date

from tm_law.schemas import LegalVersion
from tm_law.store import SECTION_PATTERN, Store, separated_references


def test_semicolon_paragraph_continues_the_immediately_preceding_section():
    assert separated_references("71/1967 § 54 ods. 1; ods. 2; odsek 3") == [
        "71/1967 § 54 ods. 1",
        "71/1967 § 54 ods. 2",
        "71/1967 § 54 odsek 3",
    ]
    assert separated_references("36/2005 § 6; 71/1967 § 54 ods. 1; ods. 2") == [
        "36/2005 § 6",
        "71/1967 § 54 ods. 1",
        "71/1967 § 54 ods. 2",
    ]
    assert separated_references("36/2005 § 8 ods. 2 písm. a; písm. b") == [
        "36/2005 § 8 ods. 2 písm. a",
        "36/2005 § 8 ods. 2 písm. b",
    ]
    assert separated_references("71/1967; ods. 2") is None
    assert separated_references("71/1967 § 54 ods. 1; ods. 2 je nejasný") is None


def version(version_id, number, year, start, end, passages):
    return LegalVersion(
        version_id=version_id,
        title="Fiktívny predpis A" if number == 9999 else "Fiktívny predpis B",
        kind="predpis",
        law_number=number,
        law_year=year,
        authority="Test",
        acquired_on=date(2026, 11, 18),
        effective_from=start,
        effective_until=end,
        provenance="Syntetický regresný záznam.",
        reuse_terms="MIT",
        fictional=True,
        passages=passages,
    )


def test_separated_references_share_date_filter_and_limit(tmp_path):
    store = Store(tmp_path)
    store.initialize()
    records = [
        version(
            "a-early",
            9999,
            2099,
            date(2022, 1, 1),
            date(2024, 1, 1),
            [{"source_id": "p7", "section": "7", "text": "Staršie prekrývajúce znenie."}],
        ),
        version(
            "a-late",
            9999,
            2099,
            date(2023, 1, 1),
            date(2025, 1, 1),
            [
                {"source_id": "p7", "section": "7", "text": "Novšie prekrývajúce znenie."},
                {"source_id": "p3", "section": "3", "text": "Ďalší paragraf toho istého predpisu."},
            ],
        ),
        version(
            "b-old",
            9998,
            2099,
            date(2020, 1, 1),
            date(2023, 1, 1),
            [{"source_id": "p2", "section": "2", "text": "Skorší úsek druhého predpisu."}],
        ),
        version(
            "b-current",
            9998,
            2099,
            date(2023, 1, 1),
            date(2024, 1, 1),
            [{"source_id": "p2", "section": "2", "text": "Účinný úsek druhého predpisu."}],
        ),
    ]
    for record in records:
        store.import_version(record)

    overlap = date(2023, 6, 1)
    limited = store.search(
        "9999/2099 § 7; 9998/2099 § 2",
        as_of=overlap,
        limit=2,
        include_fictional=True,
        kind="predpis",
    )
    assert [hit["citation_id"] for hit in limited] == ["a-late/p7", "b-current/p2"]
    wider = store.search("9999/2099 § 7; 9998/2099 § 2", as_of=overlap, limit=3)
    assert [hit["citation_id"] for hit in wider] == ["a-late/p7", "b-current/p2", "a-early/p7"]
    assert "b-old/p2" not in {hit["citation_id"] for hit in wider}

    earlier = store.search("9999/2099 § 7; 9998/2099 § 2", as_of=date(2022, 6, 1), limit=4)
    assert {hit["citation_id"] for hit in earlier} == {"a-early/p7", "b-old/p2"}

    same_law = store.search("9999/2099 § 7; § 3", as_of=overlap, limit=2)
    assert {hit["section"] for hit in same_law} == {"7", "3"}
    before_added = store.search("9999/2099 § 7; § 3", as_of=date(2022, 6, 1))
    assert {hit["section"] for hit in before_added} == {"7"}

    ordinary = store.search("9999/2099 § 7 a § 3", as_of=overlap)
    assert {hit["section"] for hit in ordinary} == {"7"}
    assert {hit["citation_id"] for hit in ordinary} == {"a-late/p7", "a-early/p7"}
    hidden = store.search("9999/2099 § 7; 9998/2099 § 2", as_of=overlap, include_fictional=False)
    assert hidden == []


def test_article_word_matches_stored_abbreviation(tmp_path):
    store = Store(tmp_path)
    store.initialize()
    store.import_version(
        version(
            "article",
            9999,
            2099,
            date(2024, 1, 1),
            date(2025, 1, 1),
            [
                {"source_id": "a1", "section": "cl-1", "text": "Prvý článok."},
                {"source_id": "a2", "section": "cl-2", "text": "Druhý článok."},
            ],
        )
    )
    day = date(2024, 6, 1)
    for query in ("9999/2099 Čl. 1", "9999/2099 Článok 1", "9999/2099 clanok 1"):
        hits = store.search(query, as_of=day)
        assert [hit["citation_id"] for hit in hits] == ["article/a1"]
    both = store.search("9999/2099 Článok 1; Článok 2", as_of=day, limit=2)
    assert [hit["citation_id"] for hit in both] == ["article/a1", "article/a2"]


def test_letter_narrows_the_paragraph(tmp_path):
    store = Store(tmp_path)
    store.initialize()
    store.import_version(
        version(
            "letters",
            9999,
            2099,
            date(2024, 1, 1),
            date(2025, 1, 1),
            [
                {
                    "source_id": "p8-b",
                    "section": "8",
                    "paragraph": "2",
                    "letter": "b",
                    "text": "Písmeno b o vyhlásení.",
                },
                {
                    "source_id": "p8-a",
                    "section": "8",
                    "paragraph": "2",
                    "letter": "a",
                    "text": "Písmeno a o splnomocnení.",
                },
            ],
        )
    )
    hits = store.search("9999/2099 § 8 ods. 2 písm. b", as_of=date(2024, 6, 1))
    assert [hit["citation_id"] for hit in hits] == ["letters/p8-b"]
    both = store.search("9999/2099 § 8 ods. 2 písm. a; písm. b", as_of=date(2024, 6, 1), limit=2)
    assert [hit["citation_id"] for hit in both] == ["letters/p8-a", "letters/p8-b"]


def test_ordinary_words_are_not_parsed_as_articles():
    prose = (
        "článok civilného procesného práva",
        "clima",
        "článok v znení predpisu",
    )
    assert [SECTION_PATTERN.search(text) for text in prose] == [None, None, None]


def test_article_boundaries_keep_ordinary_text_on_full_text_search(tmp_path):
    store = Store(tmp_path)
    store.initialize()
    store.import_version(
        version(
            "bounds",
            9999,
            2099,
            date(2024, 1, 1),
            date(2025, 1, 1),
            [
                {
                    "source_id": "prose",
                    "section": "cl-1",
                    "text": "článok civilného procesného práva ostáva v znení predpisu.",
                },
                {"source_id": "roman", "section": "cl-iv", "text": "Výslovný rímsky odkaz IV."},
                {"source_id": "five", "section": "cl-v", "text": "Výslovný rímsky odkaz V."},
                {"source_id": "word", "section": "9", "text": "Slovo clima nie je odkaz."},
            ],
        )
    )
    day = date(2024, 6, 1)
    civil = store.search("článok civilného procesného práva", as_of=day)
    assert [hit["citation_id"] for hit in civil] == ["bounds/prose"]
    clima = store.search("clima", as_of=day)
    assert [hit["citation_id"] for hit in clima] == ["bounds/word"]
    sentence = store.search("článok v znení predpisu", as_of=day)
    assert [hit["citation_id"] for hit in sentence] == ["bounds/prose"]
    explicit = {
        "9999/2099 Čl. IV": "bounds/roman",
        "9999/2099 Článok 1": "bounds/prose",
        "9999/2099 clanok 1": "bounds/prose",
        "9999/2099 Článok V": "bounds/five",
        "9999/2099 Čl. v": "bounds/five",
    }
    for query, citation in explicit.items():
        assert [hit["citation_id"] for hit in store.search(query, as_of=day)] == [citation]
    combined = store.search("9999/2099 Čl. IV; Článok 1", as_of=day, limit=2)
    assert [hit["citation_id"] for hit in combined] == ["bounds/roman", "bounds/prose"]


def test_import_indexes_only_new_version_and_preserves_citations(tmp_path):
    store = Store(tmp_path)
    store.initialize()
    old = version(
        "existing",
        9999,
        2099,
        date(2020, 1, 1),
        date(2022, 1, 1),
        [{"source_id": "p1", "text": "Testovacia značkovačka."}],
    )
    new = version(
        "batch",
        9998,
        2099,
        date(2022, 1, 1),
        date(2025, 1, 1),
        [
            {"source_id": "p1", "text": "Nezávislá žetónovňa."},
            {"source_id": "p2", "text": "Spoločná značkovačka."},
        ],
    )
    assert store.import_version(old)[1]
    digest, inserted = store.import_version(new)
    assert inserted
    assert store.import_version(new) == (digest, False)
    assert {hit["citation_id"] for hit in store.search("znackovacka", include_fictional=True)} == {
        "existing/p1",
        "batch/p2",
    }
    assert [hit["citation_id"] for hit in store.search("zetonovna", include_fictional=True)] == [
        "batch/p1"
    ]
