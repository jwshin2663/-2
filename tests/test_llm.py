import pytest

from app.llm import generate_summary


class FakePost:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, headers, json, timeout):
        self.calls.append(
            {
                "url": url,
                "headers": headers,
                "json": json,
                "timeout": timeout,
            }
        )
        response = self.responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        return response


ANALYSIS = {
    "symbol": "TEST",
    "latest_price": 110.0,
    "return_rate": 10.0,
    "moving_average": 105.0,
    "trend": "상승",
}


def test_retries_once_when_first_response_is_not_json_and_uses_llm_summary():
    post = FakePost(["not json", {"summary": "LLM 요약"}])
    counters = {"llm_calls": 0, "llm_failures": 0, "fallbacks": 0}

    summary = generate_summary(ANALYSIS, "test-key", post, counters)

    assert len(post.calls) == 2
    assert summary == "LLM 요약"
    assert counters == {"llm_calls": 2, "llm_failures": 1, "fallbacks": 0}


def test_replaces_with_template_after_two_non_json_responses():
    post = FakePost(["not json", "still not json"])
    counters = {"llm_calls": 0, "llm_failures": 0, "fallbacks": 0}

    summary = generate_summary(ANALYSIS, "test-key", post, counters)

    assert len(post.calls) == 2
    assert "10.0" in summary
    assert counters == {"llm_calls": 2, "llm_failures": 2, "fallbacks": 1}


def test_replaces_with_template_without_retry_when_post_raises():
    post = FakePost([TimeoutError("timed out")])
    counters = {"llm_calls": 0, "llm_failures": 0, "fallbacks": 0}

    summary = generate_summary(ANALYSIS, "test-key", post, counters)

    assert len(post.calls) == 1
    assert "10.0" in summary
    assert counters == {"llm_calls": 1, "llm_failures": 1, "fallbacks": 1}


@pytest.mark.parametrize("api_key", [None, ""])
def test_does_not_call_post_without_api_key(api_key):
    post = FakePost([{ "summary": "사용되면 안 됨" }])
    counters = {"llm_calls": 0, "llm_failures": 0, "fallbacks": 0}

    summary = generate_summary(ANALYSIS, api_key, post, counters)

    assert len(post.calls) == 0
    assert "10.0" in summary
    assert counters == {"llm_calls": 0, "llm_failures": 0, "fallbacks": 1}
