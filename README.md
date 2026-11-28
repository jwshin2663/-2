# Stock Lens

Yahoo Finance 데이터를 조회해 종목의 기간별 종가, 수익률, 이동평균을 보여주고, LLM이 계산 결과를 바탕으로 짧은 종목 요약을 써 주는 FastAPI 웹 앱입니다.

숫자 계산은 모두 Python 코드가 하고, LLM은 이미 계산된 수치를 문장으로 풀어 쓰는 일만 합니다. LLM 응답은 그대로 믿지 않고 검증하며, 실패하면 템플릿 요약으로 대체합니다.

## 설치

Python 3.9 이상을 준비한 뒤 프로젝트 디렉터리에서 실행합니다.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

## 실행

```bash
uvicorn main:app --reload
```

브라우저에서 `http://127.0.0.1:8000`을 열고 티커(예: `AAPL`, `005930.KS`)와 기간을 선택합니다. 인터넷 연결이 필요합니다(`yfinance`가 Yahoo Finance에서 시세를 조회합니다).

- 상태 확인: `http://127.0.0.1:8000/api/health`
- 종목 분석: `http://127.0.0.1:8000/api/analyze?symbol=AAPL&period=1mo`

`/api/analyze`는 `symbol`, `return_rate`, `moving_average`, `summary`, `used_fallback`을 반환합니다. `used_fallback`이 `true`이면 LLM 요약 대신 템플릿 요약이 쓰인 것입니다.

## LLM 요약 (선택)

요약 기능은 ChatKHU(OpenAI 호환 API)를 호출합니다. API 키는 환경 변수 `FACTCHAT_API_KEY`로만 읽으며, 코드나 저장소에 키를 넣지 않습니다.

```bash
# Windows PowerShell
$env:FACTCHAT_API_KEY = "발급받은 키"
# macOS/Linux
export FACTCHAT_API_KEY="발급받은 키"
```

키가 없어도 서비스는 정상 동작하며 템플릿 요약을 반환합니다.

| LLM이... | 이 앱은 |
|---|---|
| JSON이 아닌 응답을 줌 | 정확히 1회 재시도 |
| 두 번 실패, 타임아웃, 키 없음 | 템플릿 요약으로 대체 |
| 계산 결과와 다른 수치, 투자 권유·수익 보장 표현, 링크·HTML, 500자 초과 | 요약을 폐기하고 템플릿으로 대체 |

## 테스트

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

테스트는 실제 LLM이나 Yahoo Finance를 호출하지 않고, 가짜 `post` 함수와 가짜 주가 데이터를 주입해서 실행합니다. 인터넷이 없어도 통과합니다.

## Docker

```bash
docker build -t stock-analyzer .
docker run -p 8000:8000 -e FACTCHAT_API_KEY stock-analyzer
```

`-e FACTCHAT_API_KEY`는 현재 셸의 환경 변수 값을 컨테이너로 전달합니다(키를 명령에 직접 쓰지 않습니다).

## CI/CD

`.github/workflows/ci.yml`

- `main`에 push: `test` → `build` → `deploy` (self-hosted 러너에서 nginx 무중단 전환과 Before/During/After 검증)
- Pull request: `test`만 실행
- `test`가 실패하면 `build`와 `deploy`는 실행되지 않습니다.
- `test`는 Dockerfile과 같은 Python 3.9에서 실행됩니다.

GitHub Secrets: `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `FACTCHAT_API_KEY`

## 개발 방식

- `AGENTS.md`: 코딩 에이전트가 따르는 TDD 규칙(테스트 먼저, `test:` 커밋 다음 `feat:` 커밋)
- `docs/plan.md`: 코드를 쓰기 전에 세운 개발 계획
- `app/calculations.py`(수익률, 이동평균), `app/llm.py`(호출, 재시도, 대체), `app/summary.py`(요약 검증)

표시되는 시장 데이터와 요약은 투자 조언이 아니며, Yahoo Finance에서 조회 가능한 시점의 데이터에 따라 달라질 수 있습니다.