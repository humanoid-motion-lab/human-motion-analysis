# Codex 시작 프롬프트 — human-motion-analysis

아래 내용을 저장소 루트에서 Codex에 전달합니다.

```text
내 담당은 팀원 1이며 저장소는 human-motion-analysis다. README.md, AGENTS.md, docs/WORKFLOW.md,
Organization의 협업·데이터·인수인계 규칙을 읽고 입력과 담당 경계를 요약하라.
WSL2 Ubuntu 또는 Linux x86-64에서 기존 gh 인증과 uv를 확인하고 `uv sync --locked`를 실행한다.
첫 Issue 초안 제목은 “H01 — 인간 모션 후보 및 접근성 조사”다. 목표, 입력·라이선스, 범위, 출력,
재현 가능한 완료 기준, 담당자와 검토자를 적어라. 승인된 Issue에는
analysis/issue-<번호>-<설명> 또는 feat/issue-<번호>-<설명> 브랜치로 작업하라.
H01에서 AMASS/BABEL과 추가 후보의 공식 자료, 접근성, 버전, 원본·파생물
라이선스 및 라벨/모션 연결 가능성을 조사하라. 접근 허가 전 원본은 다운로드하지 마라.
source_review.md와 data_inventory.csv의 소스별 근거를 기록하고 팀원 3에게
스키마 검토를 요청하라. H02 이후의 라벨 정규화와 구간 추출은 별도 Issue로 준비하라.
`uv run --locked ruff check .`와 `uv run --locked pytest`를 실행하고 로컬·호스팅 결과를 각각 기록한다.
출력 경로, 승인 대상 commit과 run ID, 계약/설정 버전, 입출력 SHA-256,
재현 명령, 접근 제한과 미충족 조건을 남겨라. 실제 입력이 없으면 BLOCKED로
기록하고 합성 검증을 명시하라. 후속 단계는 해당 Issue 범위에서만 착수하라.
팀 공통 인수인계 양식으로 승인 결과를 전달하고 교차 검토를 요청하라.
```
