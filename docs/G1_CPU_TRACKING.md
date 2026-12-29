# CPU에서 G1 왼팔 참조 추종

팀원 2가 검수한 실제 Unitree G1 **Dex1 PlugCharger `episode_000953/S07`**의 관절 위치를 따라갑니다. 원본 `[137, 204)` 프레임 중 왼쪽 어깨 pitch·roll과 팔꿈치 세 관절을 제어합니다. `--match-pair`는 덱 12장 형식의 사람–G1 구간 쌍에서 채택된 G1 구간을 같은 참조 객체에 연결합니다. 초기 추종 실험의 검증 구간은 학습에 사용하지 않는 Organize Desk `000207`과 Open Bottle Cap `000269`입니다.

```text
검수 Parquet → 이름·프레임·시간 검사 → G1 참조 궤적
→ MuJoCo 직접 제어 평가 → Gymnasium과 시작 자세 샘플링
→ CPU PPO → 저장·재로딩 → 학습 전·직접 제어·학습 후 비교
```

## 준비와 실행

Python 3.12와 uv를 사용합니다. 잠금 파일의 `rl` 그룹은 PyTorch CPU 인덱스를 지정합니다. 원본 ZIP, 참조 NPZ와 모델은 Git 제외 경로에 둡니다. 팀원 2 인계 자료의 준비 과정은 로컬 `outputs/g1_tracking/2026-12-29-team2/run.md`에 있습니다.

| 설정의 입력 | 로컬 경로 |
|---|---|
| 팀원 2 ZIP을 푼 폴더 | `data/g1/handoff_to_01_2026-12-29/handoff_to_01/` |
| 학습 참조 파일 | `outputs/g1_tracking/2026-12-29-team2/plugcharger_000953_S07_reference.npz` |
| 모델과 에셋 | `data/g1/models/menagerie_unitree_g1/g1.xml`, `assets/`, `REVISION`, `LICENSE` |

모델은 Google DeepMind MuJoCo Menagerie의 [Unitree G1 고정 리비전](https://github.com/google-deepmind/mujoco_menagerie/tree/0b8773ab17a2472e819ac366cd9f73d4df352435/unitree_g1)에서 준비합니다. `REVISION`에 해당 커밋 SHA를 기록합니다. 설정에서 모델과 학습 참조의 SHA-256을 검증합니다. 검증 Parquet는 팀원 2 구간표의 SHA-256과 대조합니다.

저장소 루트에서 실행하고 각 실험에 빈 출력 경로를 지정합니다. `PYTHONPATH=src`는 프로젝트 모듈을 지정하며, 이 PC의 ROS 패키지 경로가 섞이지 않게 합니다.

```bash
uv sync --locked --group rl
export PYTHONPATH=src CUDA_VISIBLE_DEVICES= MPLBACKEND=Agg
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked --group rl python -m human_motion_analysis.g1_tracking \
  --config configs/g1_tracking.toml --out outputs/g1_tracking/direct --direct-only
uv run --locked --group rl python -m human_motion_analysis.g1_tracking \
  --config configs/g1_tracking.toml --out outputs/g1_tracking/smoke --timesteps 1024
uv run --locked --group rl python -m human_motion_analysis.g1_tracking \
  --config configs/g1_tracking.toml --out outputs/g1_tracking/initial --timesteps 10000
uv run --locked --group rl python -m human_motion_analysis.g1_tracking \
  --config configs/g1_tracking.toml --out outputs/g1_tracking/resumed \
  --resume outputs/g1_tracking/initial/policy.zip --timesteps 512
```

PPO는 512스텝의 rollout을 끝내고 갱신하므로 10,000스텝 요청은 10,240스텝까지 진행됩니다. `--resume`은 저장한 정책과 옵티마이저를 읽고, 이전 실행의 `config.toml`과 설정이 일치할 때 새 rollout을 시작합니다. 재개 실행의 `before.zip`은 재개 직전 정책입니다.

## 덱 12장 프레임 구간 쌍 입력

덱의 필드를 **쌍 한 건당 JSON 객체 하나**로 표현합니다. 현재 로컬 어댑터의 버전은 `deck12-v1`입니다. 팀원 3의 최종 내보내기 형식과는 추가 대조가 필요합니다. 한 사람 구간에 G1 구간이 여러 개 대응하면 각각 별도의 `pair_id`를 사용합니다.

| 덱 12장 항목 | 입력 필드 |
|---|---|
| 쌍 번호와 동작 단위 | `pair_id`, `motion_unit` |
| 사람 구간 | `human.clip_id`, `start_frame`, `end_frame_exclusive`, `fps` |
| G1 구간 | `g1.dataset_id`, `episode_id`, `segment_id`, `start_frame`, `end_frame_exclusive`, `fps`. `source_revision`을 제공하면 원본과 대조합니다. |
| 유사도 | `similarity.score`, `metric`, `alignment_method` |
| 뺀 구간 | `excluded_segments` 배열의 각 항목에 `side`, `start_frame`, `end_frame_exclusive`, `reason`. 없으면 빈 배열을 사용합니다. |
| 목적 메모 | `purpose_note` 문자열 |

프레임 번호는 0 기반이며 양쪽 모두 `[start_frame, end_frame_exclusive)`를 사용합니다. 사람 ID와 유사도·DTW는 매칭 근거로 보존하고, 직접 제어와 보상·시작 자세는 채택된 **G1 원본 시간축**을 사용합니다. `g1.reference`에 저장소 상대 `path`와 `sha256`을 지정하면 같은 G1 식별자와 원본 프레임을 담은 기존 참조 형식의 NPZ를 읽습니다. `g1.reference`가 없으면 설정의 `input.handoff`에서 팀원 2의 검수된 왼팔 뻗기 Parquet를 찾습니다. 어댑터는 식별자, 해시, 원본 프레임 범위, FPS, 뺀 구간과의 중복을 검증합니다. 결과에는 원본 JSON과 해시가 남고, 재개 시 같은 구간 쌍을 전달합니다.

아래 [예시 구간 쌍](../tests/fixtures/g1_match_pair.json)은 `SYNTHETIC_FIXTURE`입니다. 사람 구간과 유사도는 형식 검증용이고, G1 쪽은 팀원 2의 실측 `000953/S07` 중 `[143, 199)`를 가리킵니다.

```bash
uv run --locked --group rl python -m human_motion_analysis.g1_tracking \
  --config configs/g1_tracking.toml --match-pair tests/fixtures/g1_match_pair.json \
  --out outputs/g1_tracking/pair-smoke --timesteps 512
```

## 새 인계 자료를 한 명령으로 실행

파일을 받은 위치에서 WSL 경로 또는 따옴표로 감싼 Windows 경로를 지정합니다. 실행기가 입력 원본의 사본과 SHA-256을 `data/g1/team3/<실행 ID>/`에 보관하고, 새 실행마다 `outputs/g1_tracking/team3/<실행 ID>/`를 사용합니다. 두 경로는 Git에서 제외됩니다. `intake.json`과 `pipeline.log`에서 보관 경로, 실행 명령, 진행 상태나 오류를 확인할 수 있습니다.

```bash
bash scripts/run_g1_handoff.sh '/path/to/approved_pair.zip'
```

지원하는 입력은 다음과 같습니다.

- **`deck12-v1` JSON 한 건**은 기존 팀원 2 인계 자료를 가리키거나, `g1.reference.path`에 저장소 상대 NPZ 경로와 `sha256`을 지정합니다.
- **ZIP 한 개**에는 이름이 `match_pair.json`인 구간 쌍 한 건을 넣습니다. 새 G1 참조 NPZ를 같이 보내는 경우 `g1.reference.path`는 ZIP 안에서 `match_pair.json` 기준 상대 경로이고 SHA-256을 함께 적습니다. 실행기가 동봉 NPZ의 해시를 확인하고 학습 경로로 연결합니다. 동봉 파일을 지정하지 않으면 기존 인계 자료에서 찾습니다.

이 명령은 입력 검증 → MuJoCo 직접 제어 → CPU PPO → 저장 및 재로딩 → 평가와 그래프 내보내기를 실행합니다. 첫 실행은 [왼팔 참조 보정 설정](../configs/g1_tracking_handoff.toml)과 1,024스텝을 사용합니다. `--timesteps 10000`으로 예산을 늘릴 수 있습니다. 제어 관절이나 범위가 다른 상체 동작에는 `--config 경로.toml`을 전달합니다. 새 학습 쌍과 같은 에피소드가 기본 검증 목록에 있으면 검증에서 빼고 `run.json`에 기록합니다. 입력이나 직접 제어 검사에서 오류가 나면 PPO 전에 중단합니다.

## 학습 창 보기

`run_g1_handoff.sh`는 데스크톱 그래픽 연결이 가능할 때 MuJoCo 창을 자동으로 엽니다. 창에서 학습 구간의 직접 제어, 실제 PPO 수집 상태와 스텝 수, 저장한 정책의 반복 재생을 차례로 볼 수 있습니다. 움직임을 볼 수 있도록 제어 주기에 맞춰 화면을 갱신합니다. 창을 닫으면 화면 표시가 끝나고 진행 중인 처리는 계속됩니다. 데스크톱 연결이 없는 세션에서는 화면 없이 실행합니다. `--headless`를 붙여 항상 화면을 끄거나 `--live`를 붙여 창을 명시적으로 요청할 수 있습니다.

인계 실행기를 거치지 않고 학습 명령을 직접 쓸 때는 `--live`로 창을 활성화합니다.

```bash
LIBGL_ALWAYS_SOFTWARE=1 uv run --locked --group rl python -m human_motion_analysis.g1_tracking \
  --config outputs/g1_tracking/2026-12-29-residual/config.toml \
  --out outputs/g1_tracking/live-replay --timesteps 2048 --live
```

## 환경과 보상

- **물리** – 골반은 Menagerie `stand` 자세에 고정합니다. 중력과 충돌을 적용하고 나머지 관절은 위치 액추에이터로 `stand` 자세를 유지합니다. 한 제어 주기는 1/30초이며 MuJoCo 물리 스텝 10개를 실행합니다.
- **관측** – 현재 위치·속도, 다음 목표 위치·오차, 참조 진행률을 쌓습니다. 참조는 원본 G1 시간축을 사용하고 중간 샘플은 선형 보간합니다. 목표 속도는 원본 위치에서 차분한 값입니다.
- **행동** – 기본 모드는 정책의 `[-1, 1]` 출력을 설정된 관절 위치 범위로 선형 변환합니다. `[simulation].residual_rad`를 양수로 설정하면 다음 참조 위치에 해당 범위 이내의 보정값을 더합니다. 두 모드 모두 관절 위치·액추에이터 한계를 적용합니다. 직접 제어는 다음 참조 위치를 입력합니다.
- **보상** – 위치 오차 `e`에 `exp(-mean((e / 0.25 rad)^2))`를 적용합니다. 기본 설정에서 정규화 행동 변화 제곱 평균에 `0.002`, 물리·관절 한계 실패에 `1.0`의 비용을 뺍니다. 팀원 4는 `[reward]`의 정상 범위 이탈 가중치와 추종 오차 종료 기준을 조정할 수 있습니다. 현재 두 항목의 기본값은 `0`입니다.
- **초기화·종료** – 학습은 참조의 유효한 임의 프레임에서 관절 위치와 추정 속도를 초기화합니다. 평가는 첫 프레임을 사용합니다. `reset`에 `{"mode": "frame", "frame": 137}`을 주면 원본 프레임을 지정할 수 있습니다. 구간 완료와 물리 실패는 `terminated`, 최대 스텝 도달은 `truncated`입니다.

## 결과 읽기

| 출력 | 내용 |
|---|---|
| `run.json`, `config.toml` | 입력 버전·해시, 실행 설정 원본·코드 파일 해시, 모델 사양, 학습 자원, 평가 지표 |
| `policy.zip`, `before.zip`, `checkpoints/` | 최종 정책, 학습 직전 정책, 중간 체크포인트 |
| `evaluation.csv`, `tracking.csv` | 에피소드 보상, 위치·속도 RMSE, 종료 사유, 관절별 시계열 |
| `training_episodes.csv`, `training_resources.csv`, `sb3/` | 에피소드 보상·실패와 CPU/RAM 표본, SB3 진행 기록과 TensorBoard 로그 |
| `comparison.png`, `tracking.png`, `training_reward.png`, `resources.png` | 직접 제어 및 학습 전후 비교, 관절별 추종, 보상 및 자원 그래프 |

관절 위치 단위는 팀원 2의 **rad 추정**을 사용합니다. 실기 영점·부호와 접촉 시각은 추가 검증이 필요합니다. 고정 베이스와 세 관절 추종 실험의 수치로 실제 로봇의 균형, 접촉, 과제 수행 여부를 평가할 수 없습니다. 검증 표본은 두 구간이며 반복 실험과 별도 검수 표본이 필요합니다.

로컬 검사는 `uv run --locked ruff check .` 및 `uv run --locked --group rl pytest`로 실행합니다. 선택 의존성을 설치하지 않은 환경에서 시뮬레이션 테스트는 건너뜁니다.
