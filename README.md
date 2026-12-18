# 인간 모션 분석

인간 모션 출처와 행동 라벨을 구간 단위로 정리해 팀원 3에게 전달합니다.

담당은 **팀원 1**입니다. 인간 모션 출처·행동 구간·매니페스트를 관리합니다.

## 시작하기

Organization 초대 수락과 저장소 접근 확인 후 실행합니다.

```bash
gh auth status
gh repo clone humanoid-motion-lab/human-motion-analysis
cd human-motion-analysis
```

WSL2 Ubuntu 또는 Linux x86-64에서 Git, GitHub CLI, uv를 사용합니다. Python 3.12는 uv가 선택합니다.

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked pytest
```

[시작 프롬프트](docs/START_PROMPT.md)를 저장소 루트의 Codex에 전달합니다. 첫 Issue는 **H01 — 인간 모션 후보 및 접근성 조사**로 준비합니다.

[작업 가이드](docs/WORKFLOW.md) · [분석 등록부](configs/registry.toml)

[팀 온보딩](https://github.com/humanoid-motion-lab/.github/blob/main/docs/ONBOARDING.md) · [협업 규칙](https://github.com/humanoid-motion-lab/.github/blob/main/CONTRIBUTING.md) · [인수인계](https://github.com/humanoid-motion-lab/.github/blob/main/docs/HANDOFF.md)
