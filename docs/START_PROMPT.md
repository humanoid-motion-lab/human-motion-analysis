# Codex 시작 프롬프트 — human-motion-analysis

아래 내용을 저장소 루트에서 Codex에 전달합니다.

```text
내 담당은 팀원 1이며 저장소는 human-motion-analysis다. README.md, AGENTS.md, docs/WORKFLOW.md,
Organization의 협업·데이터·인수인계 규칙을 읽고 입력과 담당 경계를 요약하라.
WSL2 Ubuntu 또는 Linux x86-64에서 기존 gh 인증과 uv를 확인하고 `uv sync --locked`를 실행한다.
H01 문서 조사는 완료됐다. Issue #4와 configs/registry.toml에서 H01-1 상태를 확인하라.
RoboMoCap LM01을 주 입력으로 사용한다. 배포 버전과 카탈로그·파일 목록을 확인하고,
승인 전에는 원본을 받지 마라. 원본은 개인 WSL2의 Git 외부에만 저장한다.
합성 입력으로 실파일 검증을 대체하지 마라. H02·H03은 별도 승인된 Issue에서 진행하라.
`uv run --locked ruff check .`와 `uv run --locked pytest`를 실행하고 로컬·호스팅 결과를 각각 기록한다.
출력 경로, 승인 대상 commit과 run ID, 계약/설정 버전, 입출력 SHA-256,
재현 명령, 접근 제한과 미충족 조건을 남겨라. 실제 입력이 없으면 BLOCKED로
기록하고 합성 검증을 명시하라. 후속 단계는 해당 Issue 범위에서만 착수하라.
팀 공통 인수인계 양식으로 승인 결과를 전달하고 교차 검토를 요청하라.
```
