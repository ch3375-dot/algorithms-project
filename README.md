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

- 모든 무작위 요소는 시드로 고정되어 있습니다(`SEED = 2026`). **노드 수·수 품질은 완전히 재현**되고, 실행 시간(ms)은 컴퓨터마다 달라집니다(비율·기울기는 비슷해야 합니다).
- 실험 입력 데이터는 따로 파일이 없습니다. 국면 30개(초반 6수/중반 12수/후반 18수 진행 상태 각 10개)는 `make_positions()`가 시드로 생성합니다.
- 실험 시간 측정은 다른 프로그램을 끄고 순서대로(병렬 X) 돌리는 것을 권장합니다.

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

- 직접 작성: `src/` 전체 (알고리즘 구현, 실험, 그래프 코드).
- 참고한 아이디어: 커넥트4 비트보드 표현은 Pascal Pons의 공개 설명(http://blog.gamesolver.org/)의 아이디어(열당 7비트, mask/position 두 정수)를 참고해 직접 다시 구현했습니다. 코드를 복사하지 않았습니다.
- 라이브러리: 알고리즘은 표준 라이브러리(`math`, `random`, `time`, `tracemalloc`, `multiprocessing`)만 사용. `matplotlib`은 그래프 그리기에만 사용.
- AI 사용 내역은 보고서 마지막 장에 기록했습니다.
