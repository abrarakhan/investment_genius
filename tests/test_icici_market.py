import sys
import types

from src.services import icici_market


class FakeBreezeConnect:
    calls = []

    def __init__(self, api_key):
        self.api_key = api_key

    def generate_session(self, api_secret, session_token):
        self.api_secret = api_secret
        self.session_token = session_token

    def get_quotes(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "Success": [
                {
                    "ltp": "100.50",
                    "previous_close": "99.50",
                    "open": "99.75",
                    "high": "101.00",
                    "low": "98.90",
                    "volume": "12345",
                }
            ]
        }


def test_get_live_quotes_uses_breeze_cash_quote(monkeypatch):
    fake_module = types.SimpleNamespace(BreezeConnect=FakeBreezeConnect)
    monkeypatch.setitem(sys.modules, "breeze_connect", fake_module)
    monkeypatch.setenv("ICICI_BREEZE_API_KEY", "api-key")
    monkeypatch.setenv("ICICI_BREEZE_API_SECRET", "api-secret")
    monkeypatch.setenv("ICICI_BREEZE_SESSION_TOKEN", "session-token")
    FakeBreezeConnect.calls = []

    result = icici_market.get_live_quotes(["reliance"])

    assert result.iloc[0]["symbol"] == "RELIANCE"
    assert result.iloc[0]["last_price"] == 100.5
    assert result.iloc[0]["change"] == 1.0
    assert FakeBreezeConnect.calls[0]["exchange_code"] == "NSE"
    assert FakeBreezeConnect.calls[0]["product_type"] == "cash"


def test_get_live_quotes_uses_selected_exchange(monkeypatch):
    fake_module = types.SimpleNamespace(BreezeConnect=FakeBreezeConnect)
    monkeypatch.setitem(sys.modules, "breeze_connect", fake_module)
    monkeypatch.setenv("ICICI_BREEZE_API_KEY", "api-key")
    monkeypatch.setenv("ICICI_BREEZE_API_SECRET", "api-secret")
    monkeypatch.setenv("ICICI_BREEZE_SESSION_TOKEN", "session-token")
    FakeBreezeConnect.calls = []

    icici_market.get_live_quotes(["reliance"], exchange_code="BSE")

    assert FakeBreezeConnect.calls[0]["exchange_code"] == "BSE"


def test_get_missing_icici_credentials(monkeypatch):
    monkeypatch.delenv("ICICI_BREEZE_API_KEY", raising=False)
    monkeypatch.delenv("ICICI_BREEZE_API_SECRET", raising=False)
    monkeypatch.delenv("ICICI_BREEZE_SESSION_TOKEN", raising=False)

    assert icici_market.icici_credentials_available() is False
    assert icici_market.get_missing_icici_credentials() == [
        "ICICI_BREEZE_API_KEY",
        "ICICI_BREEZE_API_SECRET",
        "ICICI_BREEZE_SESSION_TOKEN",
    ]
