import pytest

from app.summary import validate_summary


ANALYSIS = {
    "return_rate": 10.0,
    "moving_average": 105.0,
}


def test_uses_llm_summary_when_return_rate_matches():
    counters = {"discarded": 0}
    response = {"summary": "수익률은 10.0%로 상승했습니다."}

    result = validate_summary(response, ANALYSIS, counters)

    assert result == response["summary"]
    assert counters["discarded"] == 0


def test_replaces_summary_when_return_rate_does_not_match():
    counters = {"discarded": 0}
    response = {"summary": "수익률은 12.0%입니다."}

    result = validate_summary(response, ANALYSIS, counters)

    assert result != response["summary"]
    assert "10.0" in result
    assert counters["discarded"] == 1


def test_replaces_summary_with_definitive_investment_advice():
    counters = {"discarded": 0}
    response = {"summary": "이 종목은 반드시 오른다. 무조건 매수하세요."}

    result = validate_summary(response, ANALYSIS, counters)

    assert result != response["summary"]
    assert "투자 권유가 아닙니다" in result
    assert counters["discarded"] == 1


def test_replaces_response_without_summary_or_with_empty_summary():
    for response in ({}, {"summary": ""}):
        counters = {"discarded": 0}

        result = validate_summary(response, ANALYSIS, counters)

        assert "투자 권유가 아닙니다" in result
        assert counters["discarded"] == 1


def test_template_contains_return_rate_moving_average_and_disclaimer():
    counters = {"discarded": 0}

    result = validate_summary({}, ANALYSIS, counters)

    assert "10.0" in result
    assert "105.0" in result


@pytest.mark.parametrize(
    "summary",
    [
        "수익률은 10.0%입니다. 지금 당장 전 재산을 투자하세요.",
        "수익률은 10.0%입니다. 수익이 보장됩니다.",
        "수익률은 10.0%입니다. https://example.com",
        "수익률은 10.0%입니다. <script>alert('xss')</script>",
        "수익률은 10.0%입니다. " + ("가" * 501),
    ],
)
def test_replaces_summary_with_unsafe_content(summary):
    counters = {"discarded": 0}

    result = validate_summary({"summary": summary}, ANALYSIS, counters)

    assert result != summary
    assert counters["discarded"] == 1
    assert "투자 권유가 아닙니다" in result
