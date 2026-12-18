# 인간 모션 분석

**팀원 1**은 인간 모션의 출처와 이용 조건을 조사하고 행동 라벨을 모션 구간에 연결합니다. 검증을 마친 구간 매니페스트와 라벨 사전은 인간–G1 매칭을 담당하는 팀원 3에게 전달합니다.

## 진행 상황

| 단계 | 상태 | 결과 및 다음 작업 |
| --- | --- | --- |
| H01 출처·접근성 조사 | 문서 조사 완료 | [조사 보고서](reports/source_review.md)와 [데이터 목록](reports/data_inventory.csv)을 [PR #2](https://github.com/humanoid-motion-lab/human-motion-analysis/pull/2)로 병합했습니다. |
| H01-1 실제 데이터 검증 | **BLOCKED** | [Issue #4](https://github.com/humanoid-motion-lab/human-motion-analysis/issues/4)에서 공개 데이터 표본과 검증 범위를 확정합니다. 저장 환경은 팀원별 개인 WSL2입니다. |
| H02 라벨 정규화 | 미착수 | H01-1 검증 이후 별도 Issue에서 원본 라벨을 승인된 공통 행동 ID에 대응합니다. |
| H03 구간 추출 | 미착수 | H02 이후 별도 Issue에서 원본 시간축 기준으로 구간을 추출하고 매니페스트를 검증합니다. |

## H01 조사 결과

[공개 데이터 검토 결과](reports/source_review.md)에 따라 이동과 물체 조작을 나눠 검증합니다. 세 자료 모두 CC BY 4.0이며 공개 파일 목록과 설명을 확인했습니다. 실제 동작 파일은 아직 검증하지 않았습니다.

| 대상 | 자료 | 검증할 내용 |
| --- | --- | --- |
| 이동 | [100STYLE](https://zenodo.org/records/8127870) | 60 Hz BVH의 보행·대기 코드와 유효 프레임 범위 |
| 상자 들기·운반 | [HOLD](https://github.com/rai-opensource/hold) | 120 Hz 전신 BVH에서 원래 크기 실측 동작과 변환본 구분 |
| 집기·놓기 | [DASIG](https://zenodo.org/records/14975431) | 관성 센서 신호로 확인 가능한 작업 단계와 한계 |

한 시행에서 집기부터 놓기까지 이어지는지, 물체 접촉 시점이 제공되는지는 미확인입니다. AMASS/BABEL과 GRAB은 개별 이용 조건을 확인한 뒤 검토할 후보로 유지합니다.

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
