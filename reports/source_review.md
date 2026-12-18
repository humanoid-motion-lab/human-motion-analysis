# H01 인간 모션 출처와 검증 결과

팀원 1 → 팀원 3 · [Issue #7](https://github.com/humanoid-motion-lab/human-motion-analysis/issues/7) · 교차 검토 대기

[파일 목록](data_inventory.csv)은 실제로 확인한 원본 5개의 경로, 배포 버전과 SHA-256을 기록합니다.
[입력 설정](../configs/sources.toml)은 배포 리비전과 파일명을 고정합니다. 원본과 영상은 Git 외부에 보관합니다.

## MOSAIC · 인간 전신 모션과 G1 변환본의 연결 후보

[광학식 인간 모션](https://huggingface.co/datasets/BAAI-Humanoid/MOSAIC_Dataset/tree/55aa4c537fe1b9d0f5cdeb915f87c01ba46cfded/human/optical_mocap) 두 파일 모두 SMPL-X, 100 Hz입니다. poses는 프레임당 165개 회전 파라미터, trans는 이동값 3개입니다. 두 배열의 길이가 같고 수치 배열에서 비정상값이 발견되지 않았습니다.

| 인간 파일 | 프레임 / 길이 | 촬영 지시 | 대응 후보 |
| --- | --- | --- | --- |
| DA10_stageii.npz | 6,196 / 61.96초 | 가상의 냄비 젓기 | g1_DA10_stageii.npz |
| DA11_stageii.npz | 6,199 / 61.99초 | 바닥 쓸기 | g1_DA11_stageii.npz |

길이는 프레임 수를 FPS로 나눈 값입니다. [촬영 지시문](https://huggingface.co/datasets/BAAI-Humanoid/MOSAIC_Dataset/blob/55aa4c537fe1b9d0f5cdeb915f87c01ba46cfded/motion_prompt/Motion_Prompt_Daily_Activities.pdf)의 DA10·DA11이 각각 한 번 일치했습니다. 지시문으로 세부 구간이나 접촉을 확정할 수 없습니다.
[G1 폴더](https://huggingface.co/datasets/BAAI-Humanoid/MOSAIC_Dataset/tree/55aa4c537fe1b9d0f5cdeb915f87c01ba46cfded/G1/optical_mocap)에서 대응 파일명만 확인했습니다. 팀원 3이 시간축과 관절 대응을 검토해야 합니다. 변환본은 로봇 성공 실측 집계에서 제외합니다.

[BAAI-Humanoid MOSAIC](https://huggingface.co/datasets/BAAI-Humanoid/MOSAIC_Dataset)의 데이터 공유 시 [CDLA-Permissive-2.0](https://cdla.dev/permissive-2-0/) 사본을 함께 제공합니다. 외부 모델의 별도 약관도 확인합니다.

## RoboMoCap · 물체를 집어 옮기고 선반에 놓는 과제

[LM01/session_001](https://huggingface.co/datasets/BitRobot/robomocap/tree/9f8bd3fef17c236fd6521e47dd7ba909d76bbe9d/actions/locomanipulation/LM01/session_001)의 메타데이터, 주석, 전신 골격을 확인했습니다. 23관절, 120 Hz, Z축 위쪽, 미터 단위이며 회전은 XYZW입니다. 16,084프레임 중 16,077개가 유효합니다. 마지막 시각은 134.025초입니다.

- 프레임 1~7은 회전값이 유효하지 않습니다. 첫 과제 주석과 3프레임이 겹칩니다. 공급자의 품질 경고도 함께 검토합니다.
- 두 주석은 전체 과제를 설명합니다. 세션 기준 t_start와 t_end를 사용합니다. 물체 궤적, 손 접촉·해제와 배치 성공은 UNKNOWN입니다.

[BitRobot RoboMoCap](https://huggingface.co/datasets/BitRobot/robomocap) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)에 따라 출처, 라이선스, 변경 사항을 표시합니다.

## 재현과 제한

로컬 실행 ID는 MOSAIC의 mosaic-da10-da11과 RoboMoCap의 LM01-session001-4f00f5b입니다. 당시 코드 기준은 4f00f5b입니다.
기존 보고서와 해시는 각 실행 폴더에 보존합니다. 코드가 변경된 후 원실행을 재현할 때는 당시 커밋을 사용합니다.

저장소 루트에서 아래 명령으로 기존 파일의 해시를 재검사합니다. MOSAIC 경로는 두 NPZ가 있는 외부 폴더로 지정합니다. RoboMoCap 경로는 내려받기 도구의 기본 위치입니다.

```bash
uv run --locked python src/human_motion_analysis/verify_inputs.py --mosaic-dir "$MOSAIC_DIR"
```

이 검사는 파일 일치 여부만 판정합니다. 팀원 3의 검토 전이며 라벨 정규화와 구간 추출은 별도 Issue에서 진행합니다.

휴머노이드 적용 전에는 관절 구조와 가동 범위, 신체 비율, 손과 물체 및 발과 지면의 접촉 조건, 동적 안정성을 별도로 검증해야 합니다.
