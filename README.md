# 인간 모션 분석

**팀원 1**은 인간 모션의 출처와 이용 조건을 조사하고 행동 라벨을 모션 구간에 연결합니다. 검증을 마친 구간 매니페스트와 라벨 사전은 인간–G1 매칭을 담당하는 팀원 3에게 전달합니다.

## 진행 상황

| 단계 | 상태 | 결과 및 다음 작업 |
| --- | --- | --- |
| H01 출처·접근성 조사 | 문서 조사 완료 | [조사 보고서](reports/source_review.md)와 [데이터 목록](reports/data_inventory.csv)을 [PR #2](https://github.com/humanoid-motion-lab/human-motion-analysis/pull/2)로 병합했습니다. |
| H01-1 실제 데이터 검증 | **BLOCKED** | [Issue #4](https://github.com/humanoid-motion-lab/human-motion-analysis/issues/4)에서 파일별 이용 권한, 검증 범위와 외부 저장 경로를 확인합니다. |
| H02 라벨 정규화 | 미착수 | H01-1 검증 이후 별도 Issue에서 원본 라벨을 승인된 공통 행동 ID에 대응합니다. |
| H03 구간 추출 | 미착수 | H02 이후 별도 Issue에서 원본 시간축 기준으로 구간을 추출하고 매니페스트를 검증합니다. |

## H01 조사 결과

첫 검증 후보는 **AMASS의 BMLmovi 모션과 BABEL 행동 주석**입니다. 두 사이트의 로그인과 목록·형식은 확인했습니다. 원본은 아직 내려받지 않아 실제 파일 연결률과 시간 오차는 확인하지 못했습니다.

- **AMASS**에서 BMLmovi 모션 1,864개와 SMPL+H 및 SMPL-X 모델을 제공합니다. BABEL과 호환되는 배포본은 확인이 필요합니다.
- **BABEL**의 `feat_p`는 AMASS 모션 파일의 상대 경로입니다. 시퀀스 전체 설명과 구간별 주석을 구분하고, 구간의 시작·종료 시간은 초 단위로 읽습니다.
- **GRAB**은 물체 자세와 신체 접촉 정보가 필요한 경우를 위한 추가 후보입니다.

팀원 1이 파일별 접근 조건, 실파일 검증 범위와 승인된 외부 저장 경로를 확인한 뒤 원본을 확보합니다. 이후 배포 버전과 SHA-256을 기록하고 경로 일치 여부와 모션 길이를 검증합니다. 데이터 가공과 팀 내 전달은 각각 허용 범위를 확인할 때까지 보류합니다.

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

위 명령은 저장소의 등록부와 데이터 목록을 검사합니다. 실제 모션과 라벨의 연결 검증은 별도로 진행합니다.

[작업 가이드](docs/WORKFLOW.md) · [분석 등록부](configs/registry.toml) · [초기 환경 설정용 프롬프트](docs/START_PROMPT.md)

[팀 온보딩](https://github.com/humanoid-motion-lab/.github/blob/main/docs/ONBOARDING.md) · [협업 규칙](https://github.com/humanoid-motion-lab/.github/blob/main/CONTRIBUTING.md) · [인수인계](https://github.com/humanoid-motion-lab/.github/blob/main/docs/HANDOFF.md)
