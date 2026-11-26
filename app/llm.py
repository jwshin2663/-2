def _template_summary(analysis):
    return f"수익률은 {analysis['return_rate']}%입니다."


def generate_summary(analysis, api_key, post, counters):
    if not api_key:
        counters["fallbacks"] += 1
        return _template_summary(analysis)

    for attempt in range(2):
        counters["llm_calls"] += 1
        try:
            response = post(
                "https://api.factchat.example/v1/chat/completions",
                {"Authorization": f"Bearer {api_key}"},
                analysis,
                10,
            )
        except Exception:
            counters["llm_failures"] += 1
            counters["fallbacks"] += 1
            return _template_summary(analysis)

        if isinstance(response, dict) and isinstance(response.get("summary"), str):
            return response["summary"]

        counters["llm_failures"] += 1
        if attempt == 0:
            continue

    counters["fallbacks"] += 1
    return _template_summary(analysis)
