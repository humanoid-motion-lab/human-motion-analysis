# 인간 모션 작업 가이드

| 단계 | 입력과 방법 | 완료 기준 |
| --- | --- | --- |
| H01 출처 조사 | MOSAIC 인간 모션과 RoboMoCap 실측을 조사합니다. 파일 ID, 지시문, 관절·시간축, 객체 근거와 이용 조건을 대조합니다. | 출처 URL·버전·접근 상태·라이선스·스켈레톤·FPS·라벨 유무와 증거를 데이터 목록에 기록합니다. |
| H02 라벨 정규화 | 원본 라벨·신뢰도·중첩 구간을 보존하고 승인된 공통 행동 ID와 대응합니다. 모호한 값은 미확인으로 유지합니다. | 라벨 사전 버전, 매핑 근거, 미매핑·복수 후보를 검토합니다. |
| H03 구간 추출 | 허용된 파일에서 원본 시간축 기준 반열린 `[start_s, end_s)` 구간을 추출합니다. 프레임 변환 규칙, 좌표계, 단위, 관절 표현, 객체·접촉 유무를 기록합니다. | 경계·중복 키·라벨 연결·누락 및 길이를 점검하고 구간 매니페스트 및 재현 기록을 인계합니다. |

## H01 입력과 검토 범위

[입력 설정](../configs/sources.toml)과 [검증 요약](../reports/source_review.md)을 함께 확인합니다.
[Issue #7](https://github.com/humanoid-motion-lab/human-motion-analysis/issues/7)은 두 출처의 검토를 관리합니다.
[Issue #4](https://github.com/humanoid-motion-lab/human-motion-analysis/issues/4)는 H01 안에서 RoboMoCap 표본을 검증하는 작업입니다.

- MOSAIC은 사람의 전신 동작과 G1 변환본을 연결할 파일 ID를 기록합니다. 실제 대응 검토와 리타게팅은 팀원 3이 담당합니다.
- RoboMoCap은 같은 시행의 집기·운반·놓기 근거를 확인합니다. 과제 설명만으로 접촉이나 성공을 판정하지 않습니다.

## 팀원 3 인계

`human_manifest.csv`는 [공통 매니페스트](https://github.com/humanoid-motion-lab/motion-contracts)의 키
`(dataset_id, episode_id, segment_id)`를 사용합니다. 원본 인간 모션은 DRAFT 계약에서
`UNKNOWN` 범주, `human_measured` 출처, `UNKNOWN` 결과를 사용합니다. 변환한 인간 모션에는
별도 이력을 둡니다. `segments.parquet`의 원본 ID·구간·단위·좌표 및 스켈레톤 버전과 함께
라벨 사전, 라이선스, 변환 기록, 허용 경로·해시, 입력 부족 사유를 전달합니다.
