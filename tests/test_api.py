from fastapi.testclient import TestClient

import main


class FakePost:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, headers, json, timeout):
        self.calls.append((url, headers, json, timeout))
        return self.responses.pop(0)


class FakeMarketData:
    def __init__(self):
        self.calls = []

    def __call__(self, symbol, period):
        self.calls.append((symbol, period))
        return {
            "dates": ["2026-01-01", "2026-01-02"],
            "closes": [100, 110],
        }


def test_invalid_symbol_or_period_returns_400_without_market_data_call(monkeypatch):
    market_data = FakeMarketData()
    monkeypatch.setattr(main, "fetch_stock_data", market_data, raising=False)
    client = TestClient(main.app)

    invalid_symbol = client.get("/api/analyze?symbol=bad%20symbol&period=1mo")
    invalid_period = client.get("/api/analyze?symbol=TEST&period=invalid")

    assert invalid_symbol.status_code == 400
    assert invalid_period.status_code == 400
    assert market_data.calls == []


def test_valid_request_returns_calculations_and_llm_summary(monkeypatch):
    market_data = FakeMarketData()
    post = FakePost([{"summary": "수익률은 10.0%입니다."}])
    monkeypatch.setattr(main, "fetch_stock_data", market_data, raising=False)
    monkeypatch.setattr(main, "llm_post", post, raising=False)
    client = TestClient(main.app)

    response = client.get("/api/analyze?symbol=TEST&period=1mo")

    assert response.status_code == 200
    body = response.json()
    assert set(body) >= {
        "symbol",
        "return_rate",
        "moving_average",
        "summary",
        "used_fallback",
    }
    assert body["symbol"] == "TEST"
    assert body["return_rate"] == 10.0
    assert body["moving_average"] == 110.0
    assert body["summary"] == "수익률은 10.0%입니다."
    assert body["used_fallback"] is False
    assert len(post.calls) == 1


def test_two_invalid_llm_responses_return_template_and_mark_fallback(monkeypatch):
    market_data = FakeMarketData()
    post = FakePost(["not json", "still not json"])
    monkeypatch.setattr(main, "fetch_stock_data", market_data, raising=False)
    monkeypatch.setattr(main, "llm_post", post, raising=False)
    client = TestClient(main.app)

    response = client.get("/api/analyze?symbol=TEST&period=1mo")

    assert response.status_code == 200
    body = response.json()
    assert body["symbol"] == "TEST"
    assert body["return_rate"] == 10.0
    assert body["moving_average"] == 110.0
    assert body["used_fallback"] is True
    assert "10.0" in body["summary"]
    assert len(post.calls) == 2
