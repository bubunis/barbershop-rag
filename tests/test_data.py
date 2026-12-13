"""Checks on the CSV file. If someone edits the data by hand, these catch mistakes."""

from datetime import date

from reviews import load_reviews

DUTCH_PROVINCES = {
    "Groningen",
    "Friesland",
    "Drenthe",
    "Overijssel",
    "Flevoland",
    "Gelderland",
    "Utrecht",
    "Noord-Holland",
    "Zuid-Holland",
    "Zeeland",
    "Noord-Brabant",
    "Limburg",
}


def test_csv_has_enough_reviews():
    assert len(load_reviews()) >= 50


def test_all_12_provinces_are_covered():
    provinces = {row["province"] for row in load_reviews()}
    assert provinces == DUTCH_PROVINCES


def test_no_field_is_empty():
    for row in load_reviews():
        for column, value in row.items():
            assert value.strip() != "", f"Empty '{column}' for {row['shop_name']}"


def test_ratings_are_between_1_and_5():
    for row in load_reviews():
        assert 1 <= int(row["rating"]) <= 5


def test_prices_look_like_real_barber_prices():
    for row in load_reviews():
        assert 5 <= float(row["price_eur"]) <= 100


def test_dates_are_real_dates():
    for row in load_reviews():
        date.fromisoformat(row["date"])  # raises an error if the date is wrong
