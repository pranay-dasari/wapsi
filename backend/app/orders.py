"""The five sample orders. They are made up: there is no shop or OMS behind them."""

import re

SAMPLE_ORDERS = [
    {"id": "WP-101", "product": "Cotton kurta", "colour": "Indigo blue", "size": "M", "sku": "KUR-IND-M"},
    {"id": "WP-102", "product": "Formal shirt", "colour": "White", "size": "L", "sku": "SHT-WHT-L"},
    {"id": "WP-103", "product": "Anarkali dress", "colour": "Maroon", "size": "S", "sku": "ANK-MAR-S"},
    {"id": "WP-104", "product": "Denim jacket", "colour": "Light blue", "size": "XL", "sku": "JKT-DNM-XL"},
    {"id": "WP-105", "product": "Palazzo set", "colour": "Mustard yellow", "size": "M", "sku": "PLZ-MUS-M"},
]


def normalise_order_id(raw: str) -> str:
    """Turn typed forms like 'wp 101' or 'WP101' into 'WP-101'.

    Anything else is returned as typed (trimmed), so an unknown ID stays visible.
    """
    text = raw.strip()
    match = re.fullmatch(r"wp[\s-]*(\d+)", text, flags=re.IGNORECASE)
    return f"WP-{match.group(1)}" if match else text
