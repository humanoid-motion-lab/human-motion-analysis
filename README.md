# 인간 모션 분석

**팀원 1**은 인간 모션의 출처와 이용 조건을 조사하고 행동 라벨을 모션 구간에 연결합니다. 검증을 마친 구간 매니페스트와 라벨 사전은 인간–G1 매칭을 담당하는 팀원 3에게 전달합니다.

## 진행 상황

| 단계 | 상태 | 결과 및 다음 작업 |
| --- | --- | --- |
| H01 출처·접근성 조사 | 문서 조사 완료 | [조사 보고서](reports/source_review.md)와 [데이터 목록](reports/data_inventory.csv)을 확인하세요. |
| H01-1 실제 데이터 검증 | **BLOCKED** | [Issue #4](https://github.com/humanoid-motion-lab/human-motion-analysis/issues/4)에서 RoboMoCap LM01 실파일 검증을 추적합니다. 저장 환경은 팀원별 개인 WSL2입니다. |
| H02 라벨 정규화 | 미착수 | H01-1 검증 이후 별도 Issue에서 원본 라벨을 승인된 공통 행동 ID에 대응합니다. |
| H03 구간 추출 | 미착수 | H02 이후 별도 Issue에서 원본 시간축 기준으로 구간을 추출하고 매니페스트를 검증합니다. |

## 주 데이터셋 · RoboMoCap

[BitRobot RoboMoCap](https://huggingface.co/datasets/BitRobot/robomocap)의 **LM01**을 사용합니다. 바닥에서 물건을 집고 방을 가로질러 운반한 뒤 허리 높이 선반에 놓는 과제입니다. [공식 카탈로그](https://huggingface.co/datasets/BitRobot/robomocap/blob/9f8bd3fef17c236fd6521e47dd7ba909d76bbe9d/metadata/primitives.json)에는 40개 세션이 등록돼 있습니다.

첫 검증 대상은 [session_001](https://huggingface.co/datasets/BitRobot/robomocap/tree/9f8bd3fef17c236fd6521e47dd7ba909d76bbe9d/actions/locomanipulation/LM01/session_001)의 메타데이터, 주석, 전신 관절 파일입니다. [등록부](configs/registry.toml)에 배포 SHA와 파일 목록을 고정했습니다. 아직 실파일이 없어 구간 경계·물체 접촉·배치 성공 여부는 미확인입니다.

[출처 및 이용 조건](reports/source_review.md)을 확인하고 원본은 각자 WSL2의 저장소 외부에 보관합니다.

## LM01 첫 세션 받기 (WSL2)

취득 승인 후 저장소 루트에서 실행하면 개인 홈의 `~/datasets/robomocap/` 아래에 버전과 세션별로 저장합니다. 합계 9,240,767바이트입니다. 기존 파일은 덮어쓰지 않고 검증합니다.

```bash
uv run --locked python src/human_motion_analysis/download.py
```

브라우저에서는 위 세션 링크에서 `meta.json`, `annotations.json`을 받고 `motions` 폴더에서 `skeleton.npz`를 받습니다. 각 파일의 다운로드 화살표를 사용합니다. 저장 시 `motions/` 하위 경로를 유지합니다.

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

인터넷 연결이 있으면 다음 명령으로 공개 카탈로그와 세션 파일 목록만 대조할 수 있습니다. 원본 세션을 내려받지 않습니다.

```bash
uv run --locked python src/human_motion_analysis/catalog.py
```

기본 pytest 검사는 저장소의 등록부와 데이터 목록을 검사합니다. 실제 모션과 라벨의 연결 검증은 별도로 진행합니다.

[작업 가이드](docs/WORKFLOW.md) · [분석 등록부](configs/registry.toml) · [초기 환경 설정용 프롬프트](docs/START_PROMPT.md)

[팀 온보딩](https://github.com/humanoid-motion-lab/.github/blob/main/docs/ONBOARDING.md) · [협업 규칙](https://github.com/humanoid-motion-lab/.github/blob/main/CONTRIBUTING.md) · [인수인계](https://github.com/humanoid-motion-lab/.github/blob/main/docs/HANDOFF.md)
