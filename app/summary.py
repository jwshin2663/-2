import re


def _template_summary(analysis):
    return (
        f"수익률은 {analysis['return_rate']}%이며, "
        f"이동평균은 {analysis['moving_average']}입니다. "
        "투자 권유가 아닙니다."
    )


def validate_summary(response, analysis, counters):
    summary = response.get("summary") if isinstance(response, dict) else None
    if not summary:
        counters["discarded"] += 1
        return _template_summary(analysis)

    if "반드시 오른다" in summary or "무조건 매수" in summary:
        counters["discarded"] += 1
        return _template_summary(analysis)

    match = re.search(r"수익률은\s*(-?\d+(?:\.\d+)?)%", summary)
    if not match or float(match.group(1)) != analysis["return_rate"]:
        counters["discarded"] += 1
        return _template_summary(analysis)

    if (
        len(summary) > 500
        or re.search(r"https?://", summary)
        or re.search(r"<[^>]+>", summary)
        or re.search(r"수익이\s*보장", summary)
        or re.search(r"(?:투자|매수|매입).*(?:하세요|하십시오|추천|권유)", summary)
    ):
        counters["discarded"] += 1
        return _template_summary(analysis)

    return summary
