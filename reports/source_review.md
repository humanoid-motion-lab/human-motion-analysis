# H01 공개 문서 조사 · 2026-12-18

팀원 1 → 팀원 3 | EVIDENCE_ONLY | 실입력 BLOCKED | [Issue #1](https://github.com/humanoid-motion-lab/human-motion-analysis/issues/1) 검토 초안

## AMASS와 BABEL을 우선 대조

[AMASS 소개](https://amass.is.tue.mpg.de/)의 15개 모션 컬렉션은 논문 기준이다.
[변경 이력](https://amass.is.tue.mpg.de/news.html)상 CMU 상호작용, BMLmovi, BMLhandball, MOYO 등은 편입 시점과 표현이 다르다.
MOYO의 SMPL-H/X 제공이 BABEL 라벨 존재를 뜻하지 않는다. [로그인](https://amass.is.tue.mpg.de/download.php) 뒤 허가된 컬렉션별 배포명·모델 버전·원 출처 약관·파일별 FPS를 확인해야 한다.

[BABEL 소개](https://babel.is.tue.mpg.de/)의 약 43시간과 [형식 설명](https://babel.is.tue.mpg.de/data.html)의 dense 및 extra 약 42시간은 집계 범위가 다르다. extra_test는 비공개다. [접근](https://babel.is.tue.mpg.de/download.php)은 별도 로그인 대상이다.
공식 BMLmovi 예시처럼 feat_p 전체를 AMASS 상대 경로와 대조한다. 파일명만으로 연결하거나 반복 디렉터리를 임의 제거하지 않는다.
승인 후 split·babel_sid·주석 ID를 보존하고 경로의 0건/다건 일치, dur와 프레임 수/FPS 차이를 보고한다.
seq_ann만 있으면 전체 시퀀스 설명으로 구분하고 frame_ann의 start_t와 end_t는 초 단위로 유지한다. 중첩 행동은 가능하며 언어만으로 물체 접촉을 확정할 수 없다.

## 물체 상호작용 보완 후보

[GRAB v1.0](https://grab.is.tue.mpg.de/)은 10명·물체 51종으로 표본 범위가 제한된다.
[공식 형식](https://github.com/otaheri/GRAB)의 120 Hz SMPL-X 모션과 물체 자세·계산된 접촉을 동일 시퀀스의 프레임으로 연결할 수 있다. 접촉은 힘 센서 실측이 아니다.
시퀀스 의도(`motion_intent`)와 행동 시작·종료 라벨은 구분한다. BABEL과 공유 키를 가정하지 않는다. 등록·약관 동의 및 참여자별 제한, 별도 모델 권리를 확인해야 한다.

## 권리 판정

[AMASS](https://amass.is.tue.mpg.de/license.html), [BABEL](https://babel.is.tue.mpg.de/license.html), [GRAB](https://grab.is.tue.mpg.de/license.html)의 License Grant와 No Distribution에 따라 개인별 비영리 연구 등 한정 목적만 검토한다.
원본·일부의 팀 내 재배포 금지. 수정 및 제3자 제공은 사전 서면 허가 확인 전 보류한다. 정규화 라벨·구간·접촉 요약의 독립 배포권도 미확인이다. 결합 시 양쪽 허가가 필요하다.
팀원 1이 이용 목적과 파생물 범위를 확인하고 팀원 3의 독립 접근권과 승인 외부 경로가 확인될 때까지 문서 근거만 공유한다.

## 미확인 항목 및 교차 검토

[목록](data_inventory.csv)의 source_id는 조사용 식별자다. 배포 버전이나 공통 계약의 dataset_id로 사용하지 않는다.
버전 근거는 공개 발표일 또는 문서 기준이며, 세 원본 모두 미취득으로 raw_sha256은 UNKNOWN이다.
공개 문서만 검토해 실제 연결률과 접근 승인은 확인하지 못했다.

| 후보 | 승인 후 확인할 사항 |
| --- | --- |
| AMASS | 컬렉션별 모델과 FPS, BABEL 배포 당시 파일명과 현재 경로의 대응표 |
| BABEL | dense와 extra 간 중복, 누락된 frame_ann, 초 단위 경계의 포함 규칙, 배포본별 라벨 수정 이력 |
| GRAB | 참여자별 이용 제한, 접촉 인덱스와 관절 버전 대응, 별도 시간 구간 라벨 존재 여부 |

팀원 3께 조사용 ID와 파일 연결 키의 구분, 초 단위 시간 필드, UNKNOWN 처리 및 파생물 접근 범위 검토를 요청한다.
