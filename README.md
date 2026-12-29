# 인간 모션 분석

인간 모션 출처와 행동 라벨을 구간 단위로 정리해 팀원 3에게 전달합니다.

담당은 **팀원 1**입니다. 인간 모션 출처·행동 구간·매니페스트를 관리합니다.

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

## G1 CPU 참조 추종 실험

검수된 실제 G1 관절 궤적을 MuJoCo에서 추종하는 CPU 강화학습 PoC입니다. 고정 베이스 G1의 왼쪽 어깨 두 관절과 팔꿈치를 제어합니다. Gymnasium 환경은 목표 관절과의 오차가 작을수록 높은 보상을 주며, 참조 궤적의 첫 자세나 임의의 중간 자세에서 시작할 수 있습니다.

- **학습 결과** · PlugCharger `000953/S07`의 약 2.2초 왼팔 뻗기를 대상으로 PPO 10,240스텝을 실행했습니다. 학습 구간의 위치 RMSE는 직접 제어 0.01384 rad, 참조 보정 정책 0.01175 rad였습니다. 학습에서 제외한 두 구간은 한 구간의 오차가 줄고 한 구간은 늘었습니다. Trash `000001/P1-S00`은 별도 직접 제어에서 0.00699 rad를 기록했습니다.
- **팀원 3 연동** · 덱 12장의 프레임 구간 쌍을 로컬 `deck12-v1` JSON으로 읽고, 채택된 G1 원본 프레임을 학습에 사용합니다. 테스트용 구간 쌍과 실측 G1 자료로 실행을 확인했습니다. 실제 승인 구간 쌍과 팀원 3의 최종 내보내기 형식 대조가 남아 있습니다.

### 학습 실행

[G1 설치·재현 가이드](docs/G1_CPU_TRACKING.md)의 위치에 모델과 승인된 인계 자료를 준비한 뒤, WSL 또는 Linux의 저장소 루트에서 실행합니다. 인계 파일은 `deck12-v1` JSON 한 건이나 `match_pair.json` 한 개를 담은 ZIP입니다.

```bash
bash scripts/run_g1_handoff.sh '/path/to/approved_pair.zip'
```

입력 사본은 `data/g1/team3/<실행 ID>/`, 정책·보상 곡선·평가표·실행 기록은 `outputs/g1_tracking/team3/<실행 ID>/`에 보관합니다. 기본 실행은 1,024스텝이며, WSLg가 연결되면 MuJoCo 창에 직접 제어 → PPO 학습 → 저장한 정책 재생이 표시됩니다. 화면이 없는 환경에서도 실행되며, `--headless`로 창을 끌 수 있습니다.

화면에서 예제의 학습을 처음부터 확인하려면 다음 명령을 실행합니다. 이 예제의 사람 구간과 유사도는 `SYNTHETIC_FIXTURE`이고, G1 구간은 검수된 실측 자료를 참조합니다.

```bash
bash scripts/run_g1_handoff.sh tests/fixtures/g1_match_pair.json --timesteps 512 --live
```

[팀 온보딩](https://github.com/humanoid-motion-lab/.github/blob/main/docs/ONBOARDING.md) · [협업 규칙](https://github.com/humanoid-motion-lab/.github/blob/main/CONTRIBUTING.md) · [인수인계](https://github.com/humanoid-motion-lab/.github/blob/main/docs/HANDOFF.md)
