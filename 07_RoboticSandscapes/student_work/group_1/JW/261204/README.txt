STAMP + CARVING / 기존 파일 구조의 통합본

열 파일: 261204_Stamp.gh
이 GH와 기존 src/, tools/, data/ 폴더를 함께 유지합니다.
카빙 동작 클래스와 경로 계산은 src/sand_operation.py 안에 있습니다.
별도 sand_terrain, carving_bridge, carving_preview, carving_export 실행 파일은 사용하지 않습니다.

사용 순서
1. 04 Carving 선택: 0=기존 스탬프, 1=한쪽, 2=양쪽, 3=지그재그, 4=드래그, 5=커브 스탬프.
2. 카빙은 02 아래 Curve 파라미터에서 우클릭 > Set Multiple Curves로 입력합니다.
3. 옆의 커브별 작업 플레인 개수 Panel에 5,6,5처럼 입력합니다.
   한 값은 모든 커브 공통. 여러 값은 입력 커브마다 하나씩입니다.
   열린 커브는 시작·끝 포함 N개 작업점, N-1개 구간입니다. 닫힌 커브는 이음점을 중복하지 않습니다.
4. 04의 Depth / Press angle / Press shift / Speed를 설정합니다.
   두 값은 시작값,끝값입니다. Motion Graph가 커브 길이 0→1을 따라 값을 변화시킵니다.
   Press angle 허용 범위는 0..80도입니다. 도구·벽·바닥 충돌 검사는 계속 적용됩니다.
5. 1·2번은 Drag=False일 때 작업점마다 상승, True일 때 접촉한 채 다음 지점으로 이동합니다.
   3·4번은 연속 이동, 5번은 개별 스탬프입니다. 다른 커브로 넘어갈 때는 상승합니다.
6. Update paths → Update imprint 순서로 눌러 도구와 옆 지형을 확인합니다.
7. Export JSON으로 현재 작업을 저장합니다.

05 간소화
직접 조절하는 것은 이동 여유(clearance), Update paths, Export JSON입니다.
나머지 입력은 01/02/04에서 넘어오는 도구·커브·동작 정보입니다.
회전 중간 자세 간격, 프레임 모드, 샘플 간격, 고급 회피 설정 UI는 제거했습니다.
스탬프·카빙 모두 핵심 동작 자세를 출력하며 회전 중간 자세를 추가하지 않습니다.
곡선을 접촉 이동할 때 필요한 추종점과 내부 충돌검사·프리뷰 샘플은 별도로 계산합니다.

05 출력
sequence: 기존 06 프리뷰에 연결하는 전체 작업 데이터.
work_planes: 커브별 작업 기준 Plane 트리. 5,6,5이면 {0}:5개 / {1}:6개 / {2}:5개.
work_counts: 위 작업 플레인의 실제 개수. 입력30,30,30이면 총90개 작업점입니다.
motion_planes: 시작·접근·누름·복귀·후퇴·끝을 포함하는 전체 목표 자세. 기본 화면에 모두 표시합니다.
info: 현재 경로·작업 개수·검사 상태.
json_path: 저장 위치.
작업점 수는 Work plane counts 패널로 확인합니다. work_planes의 별도 Plane 파라미터는 필요할 때 Preview On으로 켭니다.
Motion planes 파라미터는 Preview On, 06의 Show paths는 True로 두어 목표 자세와 연결 경로를 함께 확인합니다.
motion_planes의 좌표·방향·순서는 JSON의 expanded_operations.targets.contact_frame_in_sandbox와 일치합니다.
현재 30,30,30 / 한쪽 개별 누름에서는 작업점90개, 실제 목표 자세452개가 저장됩니다.

격자와 어트랙터
Carving=0: 기존 02 격자와 03 어트랙터/헤드 배정을 사용합니다.
Carving=1..5: 02의 Curve와 개수 입력만 사용합니다. 기존 02 격자 계산과 03 배정은 거치지 않습니다.

파일
스탬핑·카빙 공통 출력: data/out_operations.json
Export JSON을 누르면 현재 선택한 동작으로 이 파일을 갱신합니다. out_carving.json은 사용하지 않습니다.
친구 전달용 변경분: carving_handoff.zip
그룹별 추가/삭제/연결과 코드 변경 설명: CARVING_CHANGES.txt
친구 코드에는 ZIP의 patches를 문맥에 맞게 합칩니다. reference는 비교용 전체 코드입니다.
기존 robot_job.py는 같은 출력 파일의 스탬핑·카빙 형식을 자동 구분하여 전체 경로를 오프라인 검증합니다. 실제 로봇 전송·실행 기능은 없습니다.
옆 지형은 순차 절삭·퇴적 근사이며 실제 모래의 측정 결과가 아닙니다.

백업
기존 GH와 이번에 정리한 별도 terrain/carving 파일은 Codex 작업 폴더에 백업되어 있습니다.
현재 작업 폴더에는 실행용 GH 하나와 기존 이름의 src 파일을 사용합니다.
