from __future__ import annotations

import tomllib

import pytest

from fluxus_lima.config import load_profile
from fluxus_lima.profile_builder import build_profile_toml, profile_to_editor_settings


def test_visual_profile_builder_generates_a_reusable_profile(tmp_path):
    document = build_profile_toml({
        "columns": {"sku": "Артикул", "price": "Цена"},
        "required_columns": ["Название", "Категория"],
        "allowed_values": [
            {"column": "Категория", "values": ["Мебель", "Электроника"]},
            {"column": "Цвет", "values": ["Белый", "Чёрный", " Белый "]},
        ],
        "category_column": "Категория",
        "category_rules": [
            {"category": "Мебель", "required_fields": ["Материал", "Цвет"]},
            {"category": "Электроника", "required_fields": ["Мощность", "Тип питания"]},
        ],
    })

    raw = tomllib.loads(document)
    path = tmp_path / "profile.toml"
    path.write_text(document, encoding="utf-8")
    profile = load_profile(path)

    assert raw["columns"]["sku"] == "Артикул"
    assert profile.required_columns == ("Название", "Категория")
    assert profile.allowed_values == (
        ("Категория", ("Мебель", "Электроника")),
        ("Цвет", ("Белый", "Чёрный")),
    )
    assert profile.category_column == "Категория"
    assert profile.category_rules == (
        ("Мебель", ("Материал", "Цвет")),
        ("Электроника", ("Мощность", "Тип питания")),
    )


def test_visual_profile_builder_handles_quotes_newlines_and_unicode(tmp_path):
    document = build_profile_toml({
        "required_columns": ['Название "короткое"', "Поле\nстрока"],
        "allowed_values": [
            {"column": 'Тип "товара"', "values": ["Белый", "Чёрный"]},
        ],
    })
    path = tmp_path / "escaped.toml"
    path.write_text(document, encoding="utf-8")

    profile = load_profile(path)

    assert profile.required_columns == ('Название "короткое"', "Поле\nстрока")
    assert profile.allowed_values == (('Тип "товара"', ("Белый", "Чёрный")),)


@pytest.mark.parametrize(
    ("settings", "error"),
    [
        ([], "must be an object"),
        ({"unexpected": True}, "unsupported options"),
        ({"columns": []}, "Column mappings must be an object"),
        ({"columns": {"sku": 123}}, "must be text"),
        ({"required_columns": "SKU"}, "must be a list"),
        ({"required_columns": [" "]}, "cannot be empty"),
        ({"allowed_values": [{"column": "Color", "values": []}]}, "at least one allowed value"),
        ({"allowed_values": [{"column": "Color", "values": ["Red"]}, {"column": "color", "values": ["Blue"]}]}, "only be configured once"),
        ({"category_column": "Category"}, "Add at least one category rule"),
        ({"category_rules": [{"category": "Furniture", "required_fields": ["Material"]}]}, "Choose the column"),
        ({"category_column": "Category", "category_rules": [{"category": "Furniture", "required_fields": []}]}, "Add at least one required field"),
        (
            {
                "category_column": "Category",
                "category_rules": [
                    {"category": "Furniture", "required_fields": ["Material"]},
                    {"category": "furniture", "required_fields": ["Color"]},
                ],
            },
            "configured more than once",
        ),
    ],
)
def test_visual_profile_builder_rejects_invalid_settings(settings, error):
    with pytest.raises((TypeError, ValueError), match=error):
        build_profile_toml(settings)


def test_visual_profile_builder_supports_an_empty_profile(tmp_path):
    document = build_profile_toml({})
    assert document.startswith("version = 2\n\n[numbers]\n")
    profile_path = tmp_path / "empty-v2.toml"
    profile_path.write_text(document, encoding="utf-8")
    profile = load_profile(profile_path)
    assert profile.decimal_separator == "auto"
    assert profile.group_separator == "auto"


def test_visual_profile_builder_enforces_text_and_collection_limits():
    with pytest.raises(ValueError, match="too long"):
        build_profile_toml({"required_columns": ["x" * 181]})
    with pytest.raises(ValueError, match="at most 100 entries"):
        build_profile_toml({"required_columns": [f"Field {index}" for index in range(101)]})
    with pytest.raises(ValueError, match="at most 500 entries"):
        build_profile_toml({
            "allowed_values": [{
                "column": "Color",
                "values": [f"Color {index}" for index in range(501)],
            }]
        })



def test_imported_profile_preserves_advanced_settings_when_rebuilt(tmp_path):
    original = build_profile_toml({
        "columns": {"sku": "Артикул", "price": "Цена"},
        "required_columns": ["Название", "Категория"],
        "allowed_values": [
            {"column": "Цвет", "values": ["Белый", "Чёрный"]},
        ],
        "category_column": "Категория",
        "category_rules": [
            {"category": "Мебель", "required_fields": ["Материал", "Цвет"]},
        ],
        "validate_gtin": True,
        "price_drop_threshold": 35,
        "stock_drop_threshold": 60,
        "sheet_name": "Товары",
        "brand_name": "Example Agency",
        "accent_color": "#123abc",
    })
    source = tmp_path / "source.toml"
    source.write_text(original, encoding="utf-8")

    settings = profile_to_editor_settings(source)
    rebuilt = load_profile_from_text_for_test(build_profile_toml(settings), tmp_path)

    assert rebuilt.sku_column == "Артикул"
    assert rebuilt.price_column == "Цена"
    assert rebuilt.required_columns == ("Название", "Категория")
    assert rebuilt.allowed_values == (("Цвет", ("Белый", "Чёрный")),)
    assert rebuilt.category_column == "Категория"
    assert rebuilt.category_rules == (("Мебель", ("Материал", "Цвет")),)
    assert rebuilt.validate_gtin is True
    assert rebuilt.price_drop_threshold == 35
    assert rebuilt.stock_drop_threshold == 60
    assert rebuilt.sheet_name == "Товары"
    assert rebuilt.brand_name == "Example Agency"
    assert rebuilt.accent_color == "#123ABC"
    assert rebuilt.decimal_separator == "auto"
    assert rebuilt.group_separator == "auto"


def load_profile_from_text_for_test(document, tmp_path):
    path = tmp_path / "rebuilt.toml"
    path.write_text(document, encoding="utf-8")
    return load_profile(path)



def test_visual_profile_builder_exports_explicit_numeric_separators(tmp_path):
    document = build_profile_toml({
        "columns": {"sku": "SKU", "price": "Price"},
        "decimal_separator": ",",
        "group_separator": ".",
    })
    path = tmp_path / "european-profile.toml"
    path.write_text(document, encoding="utf-8")

    profile = load_profile(path)

    assert 'version = 2' in document
    assert '[numbers]' in document
    assert profile.decimal_separator == ","
    assert profile.group_separator == "."
    assert profile.price_column == "Price"


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ({"decimal_separator": ";"}, "Decimal separator"),
        ({"group_separator": ";"}, "thousands separator"),
        ({"decimal_separator": ",", "group_separator": ","}, "must be different"),
    ],
)
def test_visual_profile_builder_rejects_invalid_numeric_separators(settings, message):
    with pytest.raises(ValueError, match=message):
        build_profile_toml(settings)
