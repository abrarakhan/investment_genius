"""Lightweight local sector classification for exchange universe rows."""

from __future__ import annotations


SECTOR_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "Financial Services",
        (
            " bank",
            "bank ",
            "banc",
            "finance",
            "finserv",
            "financial",
            "capital",
            "credit",
            "housing finance",
            "microfinance",
            "nbfc",
            "securities",
            "asset management",
            "amc",
            "insurance",
            "life",
            "general insurance",
            "broking",
            "wealth",
        ),
    ),
    (
        "Information Technology",
        (
            "software",
            "technology",
            "technologies",
            "tech ",
            "infotech",
            "systems",
            "solutions",
            "digital",
            "data",
            "computers",
            "cyber",
            "it services",
        ),
    ),
    (
        "Pharmaceuticals & Healthcare",
        (
            "pharma",
            "pharmaceutical",
            "laboratories",
            "labs",
            "healthcare",
            "hospital",
            "diagnostic",
            "diagnostics",
            "medic",
            "biotech",
            "life sciences",
            "drugs",
            "remedies",
        ),
    ),
    (
        "Automobile & Auto Components",
        (
            "auto",
            "automotive",
            "motors",
            "motor",
            "vehicles",
            "wheels",
            "tyres",
            "tubes",
            "bearings",
            "forgings",
            "gears",
            "axles",
            "components",
        ),
    ),
    (
        "Consumer Goods",
        (
            "consumer",
            "foods",
            "food",
            "beverages",
            "brew",
            "distiller",
            "sugar",
            "tea",
            "coffee",
            "dairy",
            "agro",
            "fmcg",
            "retail",
            "fashion",
            "apparels",
            "garments",
            "jewellers",
            "jewellery",
            "footwear",
        ),
    ),
    (
        "Oil, Gas & Energy",
        (
            "oil",
            "gas",
            "petro",
            "petroleum",
            "energy",
            "power",
            "renewable",
            "solar",
            "wind",
            "green energy",
            "transmission",
            "grid",
        ),
    ),
    (
        "Metals & Mining",
        (
            "steel",
            "metal",
            "metals",
            "mining",
            "minerals",
            "aluminium",
            "aluminum",
            "copper",
            "zinc",
            "iron",
            "sponge",
            "alloys",
            "ferro",
        ),
    ),
    (
        "Cement & Construction Materials",
        (
            "cement",
            "concrete",
            "ceramic",
            "tiles",
            "glass",
            "pipes",
            "sanitary",
            "building products",
        ),
    ),
    (
        "Construction & Infrastructure",
        (
            "construction",
            "infrastructure",
            "infra",
            "projects",
            "engineering",
            "epc",
            "roads",
            "highways",
            "irrigation",
            "realty",
            "real estate",
            "developers",
            "properties",
        ),
    ),
    (
        "Chemicals",
        (
            "chemical",
            "chemicals",
            "fertilizer",
            "fertilisers",
            "pesticides",
            "crop",
            "speciality",
            "specialty",
            "pigments",
            "dyes",
        ),
    ),
    (
        "Textiles",
        (
            "textile",
            "textiles",
            "spinning",
            "yarn",
            "denim",
            "fabrics",
            "silk",
            "cotton",
            "woollen",
        ),
    ),
    (
        "Telecom & Media",
        (
            "telecom",
            "communication",
            "media",
            "entertainment",
            "broadcast",
            "network",
            "cinema",
            "tv",
            "cable",
        ),
    ),
    (
        "Logistics & Transportation",
        (
            "logistics",
            "shipping",
            "transport",
            "ports",
            "warehouse",
            "warehousing",
            "courier",
            "aviation",
            "airlines",
            "rail",
        ),
    ),
    (
        "Capital Goods",
        (
            "machinery",
            "machines",
            "equipment",
            "electricals",
            "electric",
            "transformers",
            "pumps",
            "tools",
            "industrial",
            "automation",
            "instruments",
        ),
    ),
)

SYMBOL_OVERRIDES = {
    "TCS": "Information Technology",
    "INFY": "Information Technology",
    "WIPRO": "Information Technology",
    "HCLTECH": "Information Technology",
    "TECHM": "Information Technology",
    "HDFCBANK": "Financial Services",
    "ICICIBANK": "Financial Services",
    "SBIN": "Financial Services",
    "AXISBANK": "Financial Services",
    "KOTAKBANK": "Financial Services",
    "BAJFINANCE": "Financial Services",
    "BAJAJFINSV": "Financial Services",
    "RELIANCE": "Oil, Gas & Energy",
    "ONGC": "Oil, Gas & Energy",
    "IOC": "Oil, Gas & Energy",
    "BPCL": "Oil, Gas & Energy",
    "HINDPETRO": "Oil, Gas & Energy",
    "MARUTI": "Automobile & Auto Components",
    "M&M": "Automobile & Auto Components",
    "TATAMOTORS": "Automobile & Auto Components",
    "SUNPHARMA": "Pharmaceuticals & Healthcare",
    "CIPLA": "Pharmaceuticals & Healthcare",
    "DRREDDY": "Pharmaceuticals & Healthcare",
    "HINDUNILVR": "Consumer Goods",
    "ITC": "Consumer Goods",
    "NESTLEIND": "Consumer Goods",
    "TATASTEEL": "Metals & Mining",
    "JSWSTEEL": "Metals & Mining",
    "HINDALCO": "Metals & Mining",
    "ULTRACEMCO": "Cement & Construction Materials",
    "GRASIM": "Cement & Construction Materials",
    "LT": "Construction & Infrastructure",
    "BHARTIARTL": "Telecom & Media",
}

COMPANY_OVERRIDES: tuple[tuple[str, str], ...] = (
    ("infosys", "Information Technology"),
    ("tata consultancy", "Information Technology"),
    ("wipro", "Information Technology"),
    ("hcl technologies", "Information Technology"),
    ("reliance industries", "Oil, Gas & Energy"),
    ("bharti airtel", "Telecom & Media"),
)


def classify_sector(symbol: object, company_name: object, industry: object = None) -> str:
    """Infer a broad sector from available symbol/company text."""
    clean_symbol = str(symbol).strip().upper()
    if clean_symbol in SYMBOL_OVERRIDES:
        return SYMBOL_OVERRIDES[clean_symbol]

    haystack = " ".join(
        str(value).strip().lower()
        for value in (symbol, company_name, industry)
        if value is not None and str(value).strip() and str(value).lower() != "nan"
    )
    for company_fragment, sector in COMPANY_OVERRIDES:
        if company_fragment in haystack:
            return sector

    padded = f" {haystack} "
    for sector, keywords in SECTOR_KEYWORDS:
        if any(keyword in padded for keyword in keywords):
            return sector
    return "Unclassified"
