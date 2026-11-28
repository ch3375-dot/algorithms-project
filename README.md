# 커넥트4 게임 에이전트 알고리즘 비교 (고급알고리즘 개인프로젝트)

같은 문제(커넥트4, 7열×6행에서 다음 수 고르기)를 푸는 세 가지 방식을 **같은 언어(Python 3)·같은 환경**에서 직접 구현하고 비교합니다.

| 방식 | 파일 | 요약 |
|---|---|---|
| Minimax | `src/agents.py` `MinimaxAgent` | 깊이 제한 minimax (negamax 형태), 가지치기 없음 |
| Alpha-Beta | `src/agents.py` `AlphaBetaAgent` | 위와 동일한 탐색 + α-β 가지치기 (수 순서: 중앙 우선 / 자연 순서) |
| MCTS | `src/agents.py` `MCTSAgent` | UCT(c=1.41) + 무작위 롤아웃 |

비교 기준: **정확성(수 품질)**, **시간**(노드 수·실행 시간), **공간**(최대 메모리) — 총 3개.

## 환경

- Python 3.10 이상 (개발·측정: Python 3.13, 리눅스, CPU 2코어)
- 그래프용 `matplotlib` 하나만 필요합니다 (`pip install -r requirements.txt`). 알고리즘 코드는 표준 라이브러리만 사용합니다.

## 실행 방법 (저장소 루트에서)

```bash
pip install -r requirements.txt

python src/test_correctness.py         # 1) 정확성 테스트 (약 5초)

python src/run_experiments.py depth        # 실험 A: 깊이별 노드 수·시간 (몇 분)
python src/run_experiments.py memory       # 실험 B: 메모리
python src/run_experiments.py mcts         # 실험 C: MCTS 시뮬레이션 수별
python src/run_experiments.py quality      # 실험 D: 탐색 깊이별 수 품질
python src/run_experiments.py tournament   # 실험 E: 리그전 (약 10~20분)
python src/run_experiments.py all          # 위를 순서대로 모두

python src/plot_results.py                 # results/*.csv -> figures/*.png, results/summary.json
```

- 모든 무작위 요소는 시드로 고정되어 있습니다(`SEED = 2026`). 같은 코드·입력·난수 시드에서는 노드 수와 선택 결과가 재현됩니다. 실행 시간과 측정 메모리, 시간 비율·회귀 기울기는 환경과 실행 부하에 따라 달라질 수 있습니다.
- 실험 입력 데이터는 따로 파일이 없습니다. 국면 30개(초반 6수/중반 12수/후반 18수 진행 상태 각 10개)는 `make_positions()`가 시드로 생성합니다.
- 실험 A~D는 순차 실행하며, 리그전 E는 코드에서 `Pool(2)`로 두 대국을 병렬 처리합니다. 시간 비교 시 실행 환경과 병렬 설정을 함께 기록해야 합니다.

## 보고서 다시 만들기

`report/report.md`가 원본입니다. pandoc, WeasyPrint, Noto Serif CJK KR 글꼴을 설치한 환경에서 저장소 루트 기준으로 실행합니다.

```bash
pip install -r requirements-report.txt
python src/build_report.py
```

수식은 matplotlib으로 SVG를 생성하고, HTML을 WeasyPrint로 PDF로 변환합니다. `report/report.html`과 `report/report.pdf`는 같은 원고에서 생성됩니다. 필요한 시스템 글꼴·렌더링 라이브러리가 설치되어 있어야 합니다.

## 폴더 구조

```
src/connect4.py          비트보드 커넥트4 규칙 (승리 판정, 수 두기)
src/agents.py            Minimax / Alpha-Beta / MCTS / Random
src/test_correctness.py  정확성 테스트
src/run_experiments.py   실험 A~E
src/plot_results.py      그래프·요약 생성
results/                 실험 원자료(CSV), summary.json, 실행 로그
figures/                 보고서에 쓴 그래프
report/                  보고서 (PDF 및 원고)
```

## 출처·라이브러리 구분

- 작성 주체: `src/`의 구현과 실험, 그래프 코드는 AI(Claude) 초안을 받아 사용했고, 주제·게임·비교 기준 선정과 최종 원고 검토는 본인이 했습니다. 구분은 `report/report.md`의 AI 사용 내역에 적었습니다.
- 참고한 아이디어: 커넥트4 비트보드 표현은 Pascal Pons의 공개 설명(http://blog.gamesolver.org/)의 아이디어(열당 7비트, mask/position 두 정수)를 참고했습니다. 구현 과정의 AI 보조 범위는 보고서에 기록했습니다. 코드를 복사하지 않았습니다.
- 라이브러리: 알고리즘은 표준 라이브러리(`math`, `random`, `time`, `tracemalloc`, `multiprocessing`)만 사용. `matplotlib`은 그래프 그리기에만 사용.
- AI 사용 내역은 보고서 마지막 장에 기록했습니다.
