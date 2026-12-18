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

## 비교용 후보

팀원별 개인 WSL2에 저장하기로 합의했다. 아래 세 자료는 별도 신청 메일 없이 공개된 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 자료다. 배포 시 제공된 저자·출처와 고지, 라이선스 링크 및 변경 내역을 표시한다. 팀 정책에 따라 원본과 개인정보는 Git에 올리지 않는다. 목록의 access는 배포 경로, status는 실파일 검증 상태다. 이번 확인은 공개 메타데이터에 한정한다.

### 이동 기준 — 100STYLE

[Ian Mason의 설명](https://www.ianxmason.com/100style/)과 [Zenodo v1](https://zenodo.org/records/8127870)을 기준으로 한다. Xsens 60 Hz, 28개 뼈, 100개 이동 스타일이다. 비교 대상은 100STYLE.zip의 전진 보행(FW)과 대기(ID) BVH다. 파일명의 동작 코드와 Frame_Cuts.csv의 유효 프레임 범위를 대조한다. 이 범위는 T 자세 등을 제외하기 위한 정보다. 물체 접촉 시점으로 사용하지 않는다.

### 상자 들기·운반 — HOLD

[RAI Institute의 HOLD](https://github.com/rai-opensource/hold/tree/f80b04d384d4ec8922c88deada878c88597a3cf9)에는 Vicon 120 Hz 실측을 후처리한 전신 BVH가 있다. [원래 크기 폴더](https://github.com/rai-opensource/hold/tree/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale)의 비반전 BVH 276건을 공개 파일 목록에서 확인했다. 전체 동작 수이며 상자 동작 수는 미확인이다.

[공식 미리보기 목록](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/docs/preview.md)으로 상자 동작 후보를 선별하고 파일명을 대조한다. 반전본, 80% 축소본, G1 변환본은 실측 표본에서 제외한다. 상자 들기와 운반은 설명에 명시돼 있다. 내려놓기 완료, 손의 접촉·해제 시점, 물체 좌표 및 성공 여부는 UNKNOWN으로 유지한다.

### 집기·놓기 보조 자료 — DASIG

[Digo 외, DASIG v2](https://zenodo.org/records/14975431)는 60명이 수행한 집기·놓기 과제의 관성 센서 신호를 제공한다. 정상 수행과 경보에 따른 급격한 동작이 섞여 있다. 경보 시각을 집기·놓기 경계로 간주하지 않는다. 센서 배치, 시간축과 이벤트 주석을 확인하기 전에는 보조 자료로만 사용한다. 신체 치수 자료는 분석에서 제외한다.

### 비교 자료를 사용할 때의 검증 기준

- 승인된 표본의 배포 식별자, 파일별 SHA-256, 원본 참조 및 검사 명령을 기록한다. Zenodo 제공 MD5는 전송 오류 확인에 추가 사용한다.
- BVH별 계층·채널 수, 프레임 수, Frame Time과 실제 행 수를 대조한다. 두 소스의 좌표계·단위와 관절 대응은 별도로 확인한다.
- 집기·운반·놓기 전 과정을 주장하려면 동일 시행에서 물체 이동과 지지·해제 근거를 확인해야 한다. 서로 다른 데이터셋의 시행을 이어 붙이지 않는다. 근거가 부족하면 확인된 동작만 보고한다.

## 기존 조건부 후보 — AMASS와 BABEL

[AMASS 소개](https://amass.is.tue.mpg.de/)의 15개 모션 컬렉션은 논문 기준이다.
[변경 이력](https://amass.is.tue.mpg.de/news.html)상 CMU 상호작용, BMLmovi, BMLhandball, MOYO 등은 편입 시점과 표현이 다르다.
MOYO의 SMPL-H/X 제공이 BABEL 라벨 존재를 뜻하지 않는다. [로그인](https://amass.is.tue.mpg.de/download.php) 뒤 허가된 컬렉션별 배포명·모델 버전·원 출처 약관·파일별 FPS를 확인해야 한다.

[BABEL 소개](https://babel.is.tue.mpg.de/)의 약 43시간과 [형식 설명](https://babel.is.tue.mpg.de/data.html)의 dense 및 extra 약 42시간은 집계 범위가 다르다. extra_test는 비공개다. [접근](https://babel.is.tue.mpg.de/download.php)은 별도 로그인 대상이다.
공식 BMLmovi 예시처럼 feat_p 전체를 AMASS 상대 경로와 대조한다. 파일명만으로 연결하거나 반복 디렉터리를 임의 제거하지 않는다.
승인 후 split·babel_sid·주석 ID를 보존하고 경로의 0건/다건 일치, dur와 프레임 수/FPS 차이를 보고한다.
seq_ann만 있으면 전체 시퀀스 설명으로 구분하고 frame_ann의 start_t와 end_t는 초 단위로 유지한다. 중첩 행동은 가능하며 언어만으로 물체 접촉을 확정할 수 없다.

## 접근 확인과 첫 연결 후보

팀원 1이 가입·로그인을 보고했고 제공한 화면에서 [AMASS 목록](https://amass.is.tue.mpg.de/download.php)과 BABEL 설명을 확인했다. 목록의 access는 화면 확인 범위, status는 실파일 검증 상태다. 두 사이트 모두 배포 버전과 파일별 추가 동의 조건은 미확인이다.

- AMASS 기본 표는 24개 컬렉션, 500명, 17,916개 모션, 3,772.45분을 표시한다. 별도 2개 컬렉션은 각각 약관과 인용 조건을 확인해야 한다.
- AMASS 연계 후보 AMASS_BMLmovi는 AMASS에 포함된 행이다. 합계에 더하지 않는다. 89명, 1,864개 모션, 174.39분이며 SMPL+H G, SMPL-X G/N이 표시된다. G는 성별 구분, N은 중립 모델이다. 공식 feat_p 예시가 있어 선정했으며 어느 배포본과 일치하는지는 미확인이다.
- [BABEL 형식](https://babel.is.tue.mpg.de/data.html)상 dense는 train.json, val.json, test.json 약 37.5시간이다. seq_ann은 하나이고 frame_ann은 없을 수 있다. 추가 주석은 extra_train.json과 extra_val.json에 복수형 키 seq_anns와 frame_anns를 사용한다. 학습·검증에 추가 주석을 쓰면 명시한다.

### BMLmovi 권리 및 인용

[BioMotion Lab 원문](https://www.biomotionlab.ca/movi/)에는 비상업적 연구 등에 대한 파생물 제작 허용과 복제·수정·제3자 제공 전 서면 허가 조건이 함께 있다. 원본과 일부의 재배포는 금지된다. 출판 시 URL만으로는 부족하며 최신 BMLmovi 설명 논문과 AMASS 처리본 사용 시 AMASS 논문(2019)을 인용한다.

AMASS 처리본은 AMASS 약관도 적용된다. 팀원 1은 내부 구간 추출·변환과 팀원 3에게 식별자·시간·라벨·관절값을 제공하는 행위를 구분해 BioMotion Lab과 AMASS/BABEL 권리자에게 허용 범위를 서면 확인한다. 독립 가입만으로 전달 권한을 추정하지 않는다. 확인 전 가공·전달은 보류한다.

## 물체 상호작용 보완 후보

[GRAB v1.0](https://grab.is.tue.mpg.de/)은 10명·물체 51종으로 표본 범위가 제한된다.
[공식 형식](https://github.com/otaheri/GRAB)의 120 Hz SMPL-X 모션과 물체 자세·계산된 접촉을 동일 시퀀스의 프레임으로 연결할 수 있다. 접촉은 힘 센서 실측이 아니다.
시퀀스 의도(`motion_intent`)와 행동 시작·종료 라벨은 구분한다. BABEL과 공유 키를 가정하지 않는다. 등록·약관 동의 및 참여자별 제한, 별도 모델 권리를 확인해야 한다.

## AMASS·BABEL·GRAB 권리 판정

[AMASS](https://amass.is.tue.mpg.de/license.html), [BABEL](https://babel.is.tue.mpg.de/license.html), [GRAB](https://grab.is.tue.mpg.de/license.html)의 License Grant와 No Distribution에 따라 개인별 비영리 연구 등 한정 목적만 검토한다.
원본·일부의 팀 내 재배포 금지. 수정 및 제3자 제공은 사전 서면 허가 확인 전 보류한다. 정규화 라벨·구간·접촉 요약의 독립 배포권도 미확인이다. 결합 시 양쪽 허가가 필요하다.
팀원 1이 이용 목적과 파생물 범위를 확인하고 팀원 3의 독립 접근권과 승인 외부 경로가 확인될 때까지 문서 근거만 공유한다.

## 미확인 항목 및 교차 검토

[목록](data_inventory.csv)의 source_id는 조사용 식별자다. 배포 버전이나 공통 계약의 dataset_id로 사용하지 않는다.
버전 근거는 공개 발표일 또는 문서 기준이며, 모든 원본이 미취득으로 raw_sha256은 UNKNOWN이다.
공개 문서만 검토해 실제 연결률과 접근 승인은 확인하지 못했다.

| 후보 | 승인 후 확인할 사항 |
| --- | --- |
| AMASS | 컬렉션별 모델과 FPS, BABEL 배포 당시 파일명과 현재 경로의 대응표 |
| BABEL | dense와 extra 간 중복, 누락된 frame_ann, 초 단위 경계의 포함 규칙, 배포본별 라벨 수정 이력 |
| GRAB | 참여자별 이용 제한, 접촉 인덱스와 관절 버전 대응, 별도 시간 구간 라벨 존재 여부 |

팀원 3께 조사용 ID와 파일 연결 키의 구분, 초 단위 시간 필드, UNKNOWN 처리 및 파생물 접근 범위 검토를 요청한다.
