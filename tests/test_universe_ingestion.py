import pandas as pd

from src.services import universe_ingestion


def test_normalise_nse_filters_eq_and_maps_columns():
    raw = pd.DataFrame(
        {
            "SYMBOL": ["ABC", "PREF"],
            "NAME OF COMPANY": ["ABC Ltd", "Preference Ltd"],
            " SERIES": ["EQ", "BE"],
            " ISIN NUMBER": ["INE000A01000", "INE000B01000"],
            "Industry": ["Software", "Finance"],
        }
    )

    result = universe_ingestion._normalise_nse(raw)

    assert result["symbol"].tolist() == ["ABC"]
    assert result.iloc[0]["company_name"] == "ABC Ltd"
    assert result.iloc[0]["isin"] == "INE000A01000"
    assert result.iloc[0]["industry"] == "Software"


def test_normalise_bse_accepts_scrip_master_shape():
    raw = pd.DataFrame(
        {
            "Scrip Code": [500325],
            "Instrument Code": ["RELIANCE"],
            "Scrip Name": ["Reliance Industries"],
            "ISIN CODE": ["INE002A01018"],
            "Security Type Flag": ["EQ"],
            "Industry": ["Refineries"],
        }
    )

    result = universe_ingestion._normalise_bse(raw)

    assert result.iloc[0]["symbol"] == "RELIANCE"
    assert result.iloc[0]["scrip_code"] == "500325"
    assert result.iloc[0]["sector"] == "Refineries"


def test_normalise_bse_accepts_public_api_shape():
    raw = pd.DataFrame(
        {
            "SCRIP_CD": ["500325"],
            "Scrip_Name": ["Reliance Industries Ltd"],
            "ISIN_NUMBER": ["INE002A01018"],
            "scrip_id": ["RELIANCE"],
            "GROUP": ["A"],
            "Industry": ["Oil & Gas"],
        }
    )

    result = universe_ingestion._normalise_bse(raw)

    assert result.iloc[0]["symbol"] == "RELIANCE"
    assert result.iloc[0]["company_name"] == "Reliance Industries Ltd"
    assert result.iloc[0]["isin"] == "INE002A01018"
    assert result.iloc[0]["industry"] == "Oil & Gas"
