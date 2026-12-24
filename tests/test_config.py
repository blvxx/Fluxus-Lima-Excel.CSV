from __future__ import annotations

import pytest

from fluxus_lima.config import CatalogProfile, load_profile


def test_loads_complete_versioned_profile(tmp_path):
    path = tmp_path / "marketplace.toml"
    path.write_text(
        """
version = 1

[columns]
sku = "Артикул продавца"
barcode = "Штрихкод"
price = "Цена"
stock = "Остаток"
category = "Категория"
required = ["Название", "Категория", "Название"]

[validation]
validate_gtin = true

[validation.category_rules]
"Мебель" = ["Материал", "Цвет"]
"Электроника" = ["Мощность", "Тип питания"]

[comparison]
price_drop_threshold = 35
stock_drop_threshold = 70

[workbook]
sheet_name = "Товары"

[report]
brand_name = "Agency & Studio"
accent_color = "#12abEF"
""",
        encoding="utf-8",
    )

    profile = load_profile(path)

    assert profile.sku_column == "Артикул продавца"
    assert profile.barcode_column == "Штрихкод"
    assert profile.price_column == "Цена"
    assert profile.stock_column == "Остаток"
    assert profile.category_column == "Категория"
    assert profile.category_rules == (
        ("Мебель", ("Материал", "Цвет")),
        ("Электроника", ("Мощность", "Тип питания")),
    )
    assert profile.required_columns == ("Название", "Категория")
    assert profile.validate_gtin is True
    assert profile.price_drop_threshold == 35
    assert profile.stock_drop_threshold == 70
    assert profile.sheet_name == "Товары"
    assert profile.brand_name == "Agency & Studio"
    assert profile.accent_color == "#12ABEF"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "Profile version"),
        ("version = 0", "Profile version"),
        ("version = -1", "Profile version"),
        ("version = 3", "Profile version"),
        ("version = 99", "Profile version"),
        ("version = 1.0", "Profile version"),
        ("version = true", "Profile version"),
        ("version = 1\n[columns]\nunknown = 'x'", "Unknown key"),
        ("version = 1\n[validation]\nvalidate_gtin = 'yes'", "must be true or false"),
        ("version = 1\n[comparison]\nprice_drop_threshold = 0", "greater than 0"),
        ("version = 1\n[columns]\nrequired = 'SKU'", "array of non-empty strings"),
        ("version = 1\n[workbook]\nsheet_name = ''", "non-empty string"),
        ("version = 1\n[report]\naccent_color = 123", "hexadecimal color string"),
        ("version = 1\n[report]\naccent_color = 'red'", "#RRGGBB"),
    ],
)
def test_rejects_invalid_profiles(tmp_path, text, message):
    path = tmp_path / "invalid.toml"
    path.write_text(text, encoding="utf-8")

    with pytest.raises((TypeError, ValueError), match=message):
        load_profile(path)


def test_rejects_malformed_toml_and_oversized_profile(tmp_path, monkeypatch):
    path = tmp_path / "broken.toml"
    path.write_text("version = [", encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid TOML profile"):
        load_profile(path)

    import fluxus_lima.config as config_module

    monkeypatch.setattr(config_module, "MAX_PROFILE_SIZE", 4)
    path.write_text("version = 1", encoding="utf-8")
    with pytest.raises(ValueError, match="256 KiB"):
        load_profile(path)


def test_loads_allowed_values_and_deduplicates_entries_case_insensitively(tmp_path):
    path = tmp_path / "marketplace.toml"
    path.write_text(
        'version = 1\n'
        '[validation.allowed_values]\n'
        '"Категория" = ["Мебель", "Освещение", "Мебель", "МЕБЕЛЬ"]\n'
        '"Цвет" = ["Белый", " Чёрный "]\n',
        encoding="utf-8",
    )

    profile = load_profile(path)

    assert profile.allowed_values == (
        ("Категория", ("Мебель", "Освещение")),
        ("Цвет", ("Белый", "Чёрный")),
    )


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("version = 1\n[validation]\nallowed_values = []", "must be a TOML table"),
        ('version = 1\n[validation.allowed_values]\n"Категория" = []', "non-empty array"),
        ('version = 1\n[validation.allowed_values]\n"Категория" = [1, 2]', "non-empty strings"),
        ('version = 1\n[validation.allowed_values]\n"Категория" = ["Мебель", " "]', "non-empty strings"),
        ('version = 1\n[validation.allowed_values]\n"" = ["Мебель"]', "column names must be non-empty"),
    ],
)
def test_rejects_invalid_allowed_values_configuration(tmp_path, text, message):
    path = tmp_path / "invalid.toml"
    path.write_text(text, encoding="utf-8")

    with pytest.raises((TypeError, ValueError), match=message):
        load_profile(path)



def test_catalog_profile_keeps_existing_positional_field_order():
    profile = CatalogProfile(
        None,
        None,
        None,
        None,
        (),
        True,
        35,
        70,
        "Products",
        "Example Agency",
        "#123456",
    )

    assert profile.validate_gtin is True
    assert profile.price_drop_threshold == 35
    assert profile.stock_drop_threshold == 70
    assert profile.sheet_name == "Products"
    assert profile.brand_name == "Example Agency"
    assert profile.accent_color == "#123456"
    assert profile.allowed_values == ()



@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("version = 1\n[validation]\ncategory_rules = []", "must be a TOML table"),
        ('version = 1\n[validation.category_rules]\n"Мебель" = []', "non-empty array"),
        ('version = 1\n[validation.category_rules]\n"Мебель" = ["Материал", 1]', "non-empty strings"),
        ('version = 1\n[validation.category_rules]\n"Мебель" = ["Материал", " "]', "non-empty strings"),
        (
            'version = 1\n[validation.category_rules]\n"Мебель" = ["Материал"]\n"мебель" = ["Цвет"]',
            "category names must be unique",
        ),
        ('version = 1\n[columns]\ncategory = "Category"', "requires validation.category_rules"),
    ],
)
def test_rejects_invalid_category_rules_configuration(tmp_path, text, message):
    path = tmp_path / "invalid.toml"
    path.write_text(text, encoding="utf-8")

    with pytest.raises((TypeError, ValueError), match=message):
        load_profile(path)


def test_rejects_more_than_one_hundred_category_rules(tmp_path):
    path = tmp_path / "too-many-categories.toml"
    lines = ["version = 1", "[validation.category_rules]"]
    lines.extend(f'"Category {index}" = ["Field"]' for index in range(101))
    path.write_text("\n".join(lines), encoding="utf-8")

    with pytest.raises(ValueError, match="at most 100 categories"):
        load_profile(path)



def test_v1_profile_remains_readable_with_conservative_numeric_defaults(tmp_path):
    path = tmp_path / "legacy-v1.toml"
    path.write_text(
        "version = 1\n[columns]\nsku = \"SKU\"\nprice = \"Price\"\n",
        encoding="utf-8",
    )

    original = path.read_bytes()
    profile = load_profile(path)

    assert profile.decimal_separator == "auto"
    assert profile.group_separator == "auto"
    assert path.read_bytes() == original


def test_v2_profile_loads_explicit_numeric_separators(tmp_path):
    path = tmp_path / "european-v2.toml"
    path.write_text(
        "version = 2\n"
        "[numbers]\n"
        'decimal_separator = ","\n'
        'group_separator = "."\n',
        encoding="utf-8",
    )

    profile = load_profile(path)

    assert profile.decimal_separator == ","
    assert profile.group_separator == "."


@pytest.mark.parametrize(
    ("numbers", "message"),
    [
        ('decimal_separator = ";"', "decimal_separator"),
        ('group_separator = ";"', "group_separator"),
        ('decimal_separator = ","\ngroup_separator = ","', "different"),
        ('unknown = true', "Unknown key"),
    ],
)
def test_v2_profile_rejects_invalid_numeric_separator_settings(
    tmp_path,
    numbers,
    message,
):
    path = tmp_path / "invalid-v2.toml"
    path.write_text(
        "version = 2\n[numbers]\n" + numbers + "\n",
        encoding="utf-8",
    )

    with pytest.raises((TypeError, ValueError), match=message):
        load_profile(path)
