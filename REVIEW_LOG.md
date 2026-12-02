# 커넥트4 프로젝트 검토 기록

GitHub의 기존 커밋은 2026년 11월 28일에 등록됐습니다. 아래에는 그 이후 실제로 진행한 검토와 수정 판단을 한국 시간 기준으로 기록합니다.

## 저장소에서 확인할 수 있는 개발 과정

- [11월 28일 첫 커밋](https://github.com/ch3375-dot/algorithms-project/commit/3277a2cf12b36212d2b14f746d5a14716107501b)에 구현과 실험 산출물이 함께 등록됐습니다. 당시 [정확성 테스트 출력](results/test_output.txt)에는 무작위 보드 20,000개의 승리 판정 대조와 Minimax·Alpha-Beta의 125개 국면·깊이 조합 비교가 남아 있습니다.
- [실험 실행 로그](results/run_log.txt)는 깊이·메모리·MCTS·수 품질·리그전의 완료를 기록합니다. [깊이 실험 대조 결과](results/exp_a_check.txt)는 두 탐색의 값 불일치가 0건임을 보여줍니다. 로그에 실행 날짜가 없어 위 첫 커밋의 날짜는 GitHub 등록일로만 기록합니다.
- 첫 등록 뒤에는 [보고서와 README 정리 및 PDF 빌드 스크립트 추가](https://github.com/ch3375-dot/algorithms-project/commit/897c4ef08a2ed85114a25df4a0cfa8f5eebf7679), [최종 기준 PDF와 AI 사용 내역 대조](https://github.com/ch3375-dot/algorithms-project/commit/ddd35d160e90c3997baae4fe41ee0adb7a596e14)가 이어졌습니다.

## 2026-12-02 · 보고서와 제출 자료 대조

- Codex로 기준 PDF와 저장소 PDF의 16쪽에서 AI 사용 내역을 추출해 대조했습니다. 도구별 역할과 검증 내역이 일치했고, 보고서 원고와 README의 역할 설명도 같은 범위로 정리돼 있었습니다.
- 첫 커밋과 현재 버전의 알고리즘 구현, 실험 실행 코드, `results/`를 비교했습니다. 변경이 없어 이번 검토에서는 제출 자료를 유지했습니다.
