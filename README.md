# 인간 모션 분석

인간 모션 출처와 행동 라벨을 구간 단위로 정리해 팀원 3에게 전달합니다.

담당은 **팀원 1**입니다. 인간 모션 출처·행동 구간·매니페스트를 관리합니다.

## 진행 현황 · 2026-12-29

RoboMoCap과 MOSAIC의 전신 모션을 주 데이터로 사용하고, OakInk2의 상체·양손·물체 조작 모션을 추가로 사용합니다. 데이터 조사와 시각화·라벨링 도구 구축을 마쳤습니다. 12월 28일 스튜디오 내보내기에는 검수한 모션 **109개**와 저장한 행동 구간 **784개**가 있습니다.

| 데이터셋 | 검수 모션 | 저장 행동 구간 |
| --- | ---: | ---: |
| RoboMoCap | 21 | 538 |
| MOSAIC | 27 | 119 |
| OakInk2 | 61 | 127 |
| **합계** | **109** | **784** |

기존 로컬 스튜디오는 `outputs/H01/studio/`에서 `bash start.sh`로 실행한 뒤 `http://127.0.0.1:8765`에서 엽니다.

팀원 2의 G1 대응 결과를 반영한 행동 카탈로그와 첫 검토표는 로컬 `outputs/human_review/handoff_check_20261223_01/`의 `Human_action_catalog.xlsx`, `first_check.csv`, `human_review.md`에 있습니다. 팀원 1과 팀원 2는 각자 기존 라벨과 구간을 재사용해 공통 행동 ID와 전달 형식을 맞춥니다. 유사도 계산과 검증은 팀원 3이 담당합니다.

### 팀원 3 인계 준비

로컬 `outputs/human_review/team3_20261228/`에 `Team1_H01_v02_XYZ22_48_OakInk2_61_20261228.zip`을 준비했습니다. 전신 모션 48개는 v0.2 XYZ22 형식으로, OakInk2 모션 61개는 별도 폴더에 상체·양손·물체 좌표와 원본 주석으로 담았습니다. ZIP 내부 파일의 SHA-256을 검증했습니다. 같은 폴더에 `build.py`, `engine.py`, `run.md`, `inputs.sha256`, `SHA256SUMS`가 있습니다. 재실행 가이드는 로컬 `docs/TEAM3_HANDOFF.md`에 있습니다.

- 전신 48개는 v0.2 엔진 검사에서 `FAIL` 0건이며, 인계 게이트는 `BLOCKED` 48건입니다. 공식 과제·물체·조건 ID와 리타게팅 검증이 미확인입니다.
- 공통 행동 ID 연결, 다른 검토자의 약 10% 표본 검수, 팀원 3의 인수 확인이 남아 있습니다. 공통 매니페스트는 변환과 검증을 마친 묶음부터 순차 인계합니다.

## 휴머노이드 연구에 사용하는 인간 모션 데이터

| 데이터셋 | 확인한 인간 모션 샘플 | 연구 목적 |
| --- | --- | --- |
| [MOSAIC](https://huggingface.co/datasets/BAAI-Humanoid/MOSAIC_Dataset) | DA10 가상의 냄비 젓기, DA11 바닥 쓸기 · SMPL-X 100 Hz | 인간 전신 모션과 Unitree G1 리타게팅 결과 비교 |
| [RoboMoCap](https://huggingface.co/datasets/BitRobot/robomocap) | LM01/session_001 물체를 집어 옮겨 선반에 놓기 · 23관절 120 Hz | 실제 물체 조작 중 팔과 몸통, 다리의 움직임 분석 |

MOSAIC의 동작 설명은 촬영 지시문 기준입니다. G1 변환본은 대응하는 파일명만 확인했고, 시간축과 관절 대응은 검증 전입니다.
RoboMoCap은 첫 7프레임의 회전값이 유효하지 않습니다. 과제 주석만으로는 손이 물체에 닿거나 떨어지는 시점과 배치 성공 여부를 확정할 수 없습니다.

원본은 Git 외부에 보관합니다. [출처·이용 조건과 검증 결과](reports/source_review.md) · [파일별 버전과 SHA-256](reports/data_inventory.csv) · [입력 설정](configs/sources.toml)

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

[시작 프롬프트](docs/START_PROMPT.md)를 저장소 루트의 Codex에 전달합니다. **H01 — 인간 모션 후보 및 접근성 조사**의 진행 상황은 [Issue #7](https://github.com/humanoid-motion-lab/human-motion-analysis/issues/7)에서 확인합니다.

[작업 가이드](docs/WORKFLOW.md) · [분석 등록부](configs/registry.toml)

[팀 온보딩](https://github.com/humanoid-motion-lab/.github/blob/main/docs/ONBOARDING.md) · [협업 규칙](https://github.com/humanoid-motion-lab/.github/blob/main/CONTRIBUTING.md) · [인수인계](https://github.com/humanoid-motion-lab/.github/blob/main/docs/HANDOFF.md)
