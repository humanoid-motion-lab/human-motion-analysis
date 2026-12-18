# H01 공개 문서 조사 · 2026-12-18

팀원 1 → 팀원 3 | EVIDENCE_ONLY | 실입력 BLOCKED | [Issue #1](https://github.com/humanoid-motion-lab/human-motion-analysis/issues/1) 조사 완료 · [Issue #4](https://github.com/humanoid-motion-lab/human-motion-analysis/issues/4) 실파일 검증

## H01-1 주 입력 — RoboMoCap

[BitRobot 배포본](https://huggingface.co/datasets/BitRobot/robomocap/tree/9f8bd3fef17c236fd6521e47dd7ba909d76bbe9d) · [논문](https://arxiv.org/abs/2611.10994) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). 공개 접근에 별도 신청 메일은 필요 없다. 배포 시 저자와 출처, 라이선스 및 변경 내역을 표시한다. 실측 전신 모션은 53개 광학 마커로 120 Hz에서 기록했다. 관절 배열의 실제 주기와 마커 수는 별도로 검증한다.

[과제 목록](https://huggingface.co/datasets/BitRobot/robomocap/blob/9f8bd3fef17c236fd6521e47dd7ba909d76bbe9d/metadata/primitives.json)에서 LM01은 바닥에서 물체를 집어 이동한 뒤 선반에 놓는 과제다. 40개 세션 중 [첫 표본](https://huggingface.co/datasets/BitRobot/robomocap/tree/9f8bd3fef17c236fd6521e47dd7ba909d76bbe9d/actions/locomanipulation/LM01/session_001)은 파일 목록만 확인했다.

| 입력 | 크기(바이트) | 승인 후 확인할 내용 |
| --- | ---: | --- |
| meta.json | 15,601 | 기록 장치·시간 기준·좌표계 |
| annotations.json | 1,664 | 주석 단위와 실제 구간 정보 유무 |
| motions/skeleton.npz | 9,223,502 | 배열 구조·관절 순서·프레임 수·단위 |

등록부의 expected_skeleton_sha256은 배포처 LFS 식별자다. 실제 파일 해시는 미확보 상태다. 데이터 카드의 물체 추적 설명만으로 이 세션의 객체 궤적이나 접촉을 확정할 수 없다. 세 파일만으로 부족하면 동일 세션의 물체 추적 경로와 시간 동기화를 추가 확인한다. 과제 지시만으로 동작 성공을 판정하지 않는다. 영상·음성·개인정보 및 별도 인체 모델은 초기 범위에서 제외한다.
