"""Tests for reviews.py: turning CSV rows into Documents."""

from reviews import load_documents, load_reviews, review_to_document

SAMPLE_ROW = {
    "shop_name": "Barbier Test",
    "city": "Utrecht",
    "province": "Utrecht",
    "date": "2026-01-01",
    "rating": "5",
    "price_eur": "25.00",
    "service": "Skin fade",
    "review": "Great fade.",
}


def test_text_contains_shop_city_and_review():
    document = review_to_document(SAMPLE_ROW, 0)
    assert "Barbier Test in Utrecht (Utrecht)" in document.page_content
    assert "Skin fade" in document.page_content
    assert "Great fade." in document.page_content


def test_metadata_has_numbers_not_text():
    document = review_to_document(SAMPLE_ROW, 0)
    assert document.metadata["rating"] == 5
    assert document.metadata["price_eur"] == 25.0


def test_row_number_becomes_the_id():
    document = review_to_document(SAMPLE_ROW, 7)
    assert document.id == "7"


def test_one_document_per_csv_row():
    assert len(load_documents()) == len(load_reviews())


def test_document_ids_are_unique():
    ids = [document.id for document in load_documents()]
    assert len(ids) == len(set(ids))
