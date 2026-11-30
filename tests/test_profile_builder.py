from __future__ import annotations

import tomllib

import pytest

from fluxus_lima.config import load_profile
from fluxus_lima.profile_builder import build_profile_toml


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


def test_visual_profile_builder_supports_an_empty_profile():
    assert build_profile_toml({}) == "version = 1\n"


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
