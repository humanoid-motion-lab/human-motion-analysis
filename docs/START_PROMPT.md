# Codex 시작 프롬프트 — human-motion-analysis

아래 내용을 저장소 루트에서 Codex에 전달합니다.

```text
내 담당은 팀원 1이며 저장소는 human-motion-analysis다. README.md, AGENTS.md, docs/WORKFLOW.md,
Organization의 협업·데이터·인수인계 규칙을 읽고 입력과 담당 경계를 요약하라.
WSL2 Ubuntu 또는 Linux x86-64에서 기존 gh 인증과 uv를 확인하고 `uv sync --locked`를 실행한다.
H01은 기존 Issue #1, #4, #7과 분석 등록부를 확인하고 중복 등록하지 마라.
configs/sources.toml에 고정한 MOSAIC 인간 전신 모션과 RoboMoCap 물체 조작 실측을 사용한다.
출처·해시·시간축·이용 조건과 미확인 사항은 reports/에 기록한다.
MOSAIC G1 변환본은 팀원 3의 대응 검토용 참조로 구분한다. 생성 모션은 제외한다.
승인 전 원본을 받지 말고 원본과 개인 경로는 Git 외부에 둔다.
승인된 Issue의 analysis/issue-<번호>-<설명> 또는 feat/issue-<번호>-<설명>에서 작업한다.
H02·H03은 별도 승인된 Issue에서 진행한다.
`uv run --locked ruff check .`와 `uv run --locked pytest`를 실행하고 로컬·호스팅 결과를 각각 기록한다.
출력 경로, 승인 대상 commit과 run ID, 계약/설정 버전, 입출력 SHA-256,
재현 명령, 접근 제한과 미충족 조건을 남겨라. 실제 입력이 없으면 BLOCKED로
기록하고 합성 검증을 명시하라. 후속 단계는 해당 Issue 범위에서만 착수하라.
팀 공통 인수인계 양식으로 승인 결과를 전달하고 교차 검토를 요청하라.
```
