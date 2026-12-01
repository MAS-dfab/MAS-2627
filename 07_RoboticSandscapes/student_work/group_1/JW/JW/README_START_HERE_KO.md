# JW 공유·테스트·실행 안내

2026-12-01 기준. 이 폴더는 GH 디자인과 ABB RRC 실행에 필요한 파일을 모은 공유 묶음이다. **친구에게 JW 폴더 전체를 보내고 폴더 구조를 유지한다.** 테스트 코드·모의 힘 제어·과거 기록은 작성자 PC의 `JW_TEST`에 보관한다.

현재 상태: 로봇 이동은 비활성이다. TCP·공구·모래판 좌표계와 검토 범위는 교육용 예시다. `data/out_operations.json`은 원래 GH 예제에서 저장한 24개 동작이며 실물 검증을 완료한 작업이 아니다.

### 확인 결과 — 2026-12-01

- 오프라인 검증 58개 통과. 검증 중 네트워크 연결·로봇 명령 전송 0.
- PC 전용 Docker `ros-master`·`ros-bridge`를 실제 시작하고 `python gofa.py bridge`에서 `bridge_connected: true` 확인. 이 점검의 로봇 명령 전송 0.
- 현재 전체 GH 예제 24개 동작은 X=525 mm가 검토 상한 500 mm를 넘어 dry-run에서 차단된다.
- 수정한 design.gh를 Rhino 8에서 다시 열었고 경로 오류 없이 계산됐다. GH save 버튼으로 24개 동작을 JW/data/out_operations.json에 실제 저장했다(스위스 현지 12:58). 원래 예제와 데이터 내용도 일치했다.
- 그 JSON의 첫 Compaction 1개만 별도로 뽑은 오프라인 CLI 시험은 통과해 3개 목표 프레임과 plan.json·frames.csv가 생성됐다. 전체 디자인은 수정하지 않았다.
- GoFa 가상 컨트롤러 응답·로봇 이동·실물 통신·힘 제어는 아직 시험하지 않았다. 현장 IP/포트/RAPID 버전/TCP/workobject 확인이 남아 있다.

## 1. 공유 파일과 실행 위치

```text
JW/
  design.gh                    GH 디자인·미리보기·JSON 저장
  config_abb.json               공통 연결/TCP/workobject/검토 범위
  gofa.py                      PC 점검·설정·통신·글자 테스트
  send_to_robot_abb.py          JSON 검토 및 RRC 실행 진입
  docker-compose.yml           ROS 통신 구성
  requirements-tested.txt      Python 패키지 버전
  README_START_HERE_KO.md        이 안내서
  .gitignore                   생성물 제외
  data/out_operations.json      GH에서 저장한 작업
  sand_abb/                    검증·RRC 연결·실행 코드
  src/sand_operation.py         GH가 사용하는 동작 클래스
  tools/shovel_tool.obj         GH 미리보기용 교육용 삽 모델
```

`design.gh`는 이제 **JW 내부의 src/tools/config_abb.json**을 읽는다. 상위 저장소 폴더를 따로 복사할 필요가 없다. 파일이나 폴더 이름을 바꾸지 않는다. 삽 모델은 실제 현장 공구가 아니라 교육용 예시이므로 실제 셀 검증에는 실제 공구 형상을 반영한다.

## 2. 친구에게 넘기기 전 테스트 순서

아래 1~5번은 PC 준비 확인, 6~7번은 RobotStudio 담당자와 하는 가상 시험, 8번은 현장 시험이다. 앞 단계의 성공이 다음 단계의 검증 완료를 뜻하지 않는다.

| 순서 | 실행/확인 | 통과 기준 |
|---|---|---|
| 1 | 아래 Python 환경에서 `python gofa.py check` | 필수 패키지 표시, 명령 전송 0. target 미설정은 현재 정상 |
| 2 | Rhino 8에서 `design.gh` 열기 | SandOperations·ShovelPreview·ShovelTCPs에 파일 경로 오류 없음 |
| 3 | GH의 `save` 버튼 클릭 | `json_path`가 JW/data/out_operations.json이며 수정 시각 갱신 |
| 4 | `python send_to_robot_abb.py --dry-run` | 입력 검사 통과 후 output/plan.json·frames.csv 생성. 아래 현재 예제의 범위 문제부터 해소해야 전체 24개가 통과 |
| 5 | PC 전용 Docker 시작 후 `python gofa.py bridge` | bridge_connected: true. 로봇 명령 전송 0 |
| 6 | 가상 GoFa의 RRC 준비 → 대상 설정 → robot 프로필 시작 → `bridge --driver` | IP/포트/프로토콜 2/토픽 일치. 이어 hello --send의 글자가 가상 펜던트에 표시 |
| 7 | 동일 JSON과 실행기로 가상 동작 검증 | 시작 자세·접근·이탈·작업 사이 이동·공구 전환 기준·도달 범위·충돌 검토 |
| 8 | 실측 설정 반영 → 실물 글자 테스트 → 현장 절차에 따른 동작 시험 | 실제 펜던트 대상 확인 및 담당자와 함께 동작 검증 |

**현재 전체 예제의 알려진 중단 원인:** 6번째 동작의 X=525 mm가 `limits.workspace_max_mm`의 X=500 mm를 넘는다. 이것은 JSON 저장 실패가 아니다. 실제 모래판 좌표계와 승인한 작업 범위에 맞춰 디자인 또는 검토 범위를 정한다. 검사를 통과시키기 위해 임의로 범위를 늘리지 않는다. 첫 합동 시험은 GH에서 Compaction 1개로 만들면 원인 구분이 쉽다.

### Python 환경

현재 작성자 PC에서는 기존 환경을 사용한다.

```powershell
Set-Location 'C:\Users\jwson\Documents\GitHub\MAS-2627\07_RoboticSandscapes\JW'
conda activate mas26_t1
python gofa.py check
python send_to_robot_abb.py --dry-run
```

친구 PC에 환경이 없으면 Conda가 설치된 터미널에서 새로 만들 수 있다. `Set-Location`은 친구 PC의 JW 경로로 바꾼다.

```powershell
conda create -n jw_rrc python=3.12 -y
conda activate jw_rrc
python -m pip install -r requirements-tested.txt
python -m pip check
python gofa.py check
```

Rhino 안의 `# venv: mas-2627` 환경과 터미널의 Conda 환경은 별개다. GH 컴포넌트는 `# r: compas`를 사용하며 Rhino 8 Python 3 스크립트 환경에서 실행한다. Conda 환경을 활성화했다고 Rhino의 패키지 환경이 바뀌지는 않는다.

## 3. Docker 사용법

Docker는 Python과 ABB RRC 사이에서 ROS 통신 프로그램을 실행한다. **RRC 실행을 맡은 PC에 Docker와 Python을 함께 둔다.** 실행을 RobotStudio 담당자에게 넘기면 그 사람 PC에 이 환경도 준비한다.

| 서비스 | 역할 | 시작 조건 |
|---|---|---|
| ros-master | ROS 노드 등록·검색 | PC 전용 단계 |
| ros-bridge | Python ↔ ROS WebSocket 연결, 이 PC의 127.0.0.1:9090 | PC 전용 단계 |
| abb-driver | ROS 명령 ↔ ABB RAPID 소켓 연결 | robot 프로필을 명시한 단계 |

필요한 것은 Docker Desktop의 **Linux 컨테이너 환경**, Compose와 `compasrrc/compas_rrc_driver:v1.1.2` 이미지다. 작성자 PC에는 모두 설치돼 있다. 친구 PC에 없으면 [Docker Desktop Windows 설치 안내](https://docs.docker.com/desktop/setup/install/windows-install/)에 따라 설치하고 시작한다. 학교 PC의 설치 권한·재부팅이 필요하면 해당 PC 담당자가 처리한다.

JW에서 아래 순서로 사용한다. 기존 가상 로봇용 스택이 9090 포트를 사용 중이면 해당 프로젝트 작업을 마치고 중지한다. 다른 폴더의 Compose와 중복 실행하지 않는다. 두 PC 서비스만 `up`해도 이미 실행 중인 JW의 `abb-driver`는 멈추지 않으므로, PC 전용 점검을 다시 시작할 때는 기존 JW 작업을 종료한 뒤 아래 `down`부터 실행한다. `down`은 로봇 정지 명령이 아니다.

```powershell
docker version
docker compose version
docker compose pull

# 이전 JW 작업을 종료한 다음, 기존 ABB 드라이버를 포함한 JW 스택 종료
docker compose --profile robot down

# PC 통신 두 서비스만 시작. ABB 드라이버는 시작하지 않음.
docker compose up -d ros-master ros-bridge
docker compose ps
python gofa.py bridge
```

`docker compose pull`은 친구 PC에서 필요한 이미지가 없을 때 내려받는 단계다. 이미지 태그를 임의의 latest로 바꾸지 않는다. Docker Desktop에 compas-rrc-jw 프로젝트가 표시된다.

### 가상 컨트롤러에 연결

같은 PC에서 실행 중인 RobotStudio 가상 컨트롤러는 Docker에서 `host.docker.internal`로 접근한다. 설치된 RRC 태스크의 실제 포트를 먼저 확인한다. 아래 30101/30201은 기존 예제 기본값이다.

```powershell
python gofa.py configure --robot-ip host.docker.internal --streaming-port 30101 --state-port 30201
docker compose --profile robot config
docker compose --profile robot up -d
python gofa.py bridge --driver
python gofa.py hello
python gofa.py hello --send
```

첫 hello는 미리보기이고 `--send`만 PrintText를 한 번 보낸다. 이 명령에는 이동이 없다. 가상 펜던트의 글자와 Python 응답을 함께 확인한다. RobotStudio가 다른 PC에 있으면 Docker에서 접속 가능한 그 PC의 확인된 IPv4를 사용한다.

### 가상 동작 시험 순서

`--execute`는 가상·실물 모두에 같은 실행 조건을 적용한다. `configure` 직후에는 `execution.enabled`와 `execution.commissioned`가 모두 false이므로 글자 테스트가 통과해도 동작 실행은 차단된다. 가상 시험에서 이 플래그를 true로 두는 것은 **선택한 가상 셀과 경로의 검토를 확인하는 것**이며 실물 셀의 검증 완료를 뜻하지 않는다.

1. RobotStudio 담당자가 가상 컨트롤러에 설정과 이름이 일치하는 `tooldata`·`wobjdata`를 준비한다. 기본 이름은 `t_sand_flat`, `t_sand_teeth`, `wobj_sand`이며, 이름만 아니라 TCP·공구 데이터·모래판 좌표계도 맞춘다.
2. GH에서 검토 범위 안의 Compaction 1개를 만들어 save로 내보낸다. 가상 셀의 도달 범위·충돌·첫 접근·이탈을 검토하고, `bridge --driver`와 가상 펜던트의 글자로 실행 대상이 그 가상 컨트롤러임을 확인한다.
3. 그 가상 시험에 대해 `config_abb.json`의 `execution.enabled`와 `execution.commissioned`를 true로 저장한 뒤 아래 dry-run을 실행한다. 성공한 `output/plan.json`의 경로와 `plan_sha256`을 검토한다. 검사 실패 시 이전 출력 파일을 이번 결과로 사용하지 않는다.

```powershell
python send_to_robot_abb.py --dry-run
```

4. **실행 전에** RobotStudio에서 검토한 방법으로 가상 로봇을 첫 목표 자세에 둔다. 첫 목표는 `output/plan.json`의 `plan.operations[0].frames[0]`이며 `[point, xaxis, yaxis]` 형식이다. 이 목표는 해당 작업의 공구와 `plan.workobject` 기준 TCP 자세다. 같은 공구·좌표계를 선택해 위치 1 mm·축 방향 2도 이내로 맞춘다. 실행기는 자동 시작 위치 접근을 만들지 않는다.
5. 방금 검토한 `plan_sha256`으로 아래 `REVIEWED_SHA256`을 바꾸고 동일 설정·JSON으로 실행한다. 설정이나 JSON을 수정했다면 3번부터 다시 검토한다.

```powershell
python send_to_robot_abb.py --execute --expected-plan-sha256 REVIEWED_SHA256 --acknowledge I_HAVE_REVIEWED_THE_CELL_AND_PATH
```

가상 시험을 마치면 두 플래그를 false로 되돌린다. 실물 IP로 `configure`할 때도 두 값은 자동으로 false가 되며, 실물 셀의 준비·검증을 별도로 완료해야 다시 허용할 수 있다.

### 실물 컨트롤러로 전환

가상 세션을 먼저 종료하고, 확인한 실물 IP·포트로 설정한다. `CONFIRMED_IP`는 그대로 실행하는 값이 아니다.

```powershell
docker compose --profile robot down
python gofa.py configure --robot-ip CONFIRMED_IP --streaming-port 30101 --state-port 30201
docker compose --profile robot config
docker compose --profile robot up -d
python gofa.py bridge --driver
python gofa.py hello --send
```

`configure`는 **config_abb.json과 .env를 함께 만들며 이동 허용 플래그를 false로 초기화**한다. .env를 따로 편집하지 않는다. JSON의 연결 값을 직접 바꿨다면 `python gofa.py export-env` 후 Compose 서비스를 재생성한다. 실제 ROS 대상이 JSON과 일치하지 않으면 명령 전송이 차단된다. 펜던트에서 관찰한 192.168.0.13은 실제 케이블 포트의 주소로 아직 검증하지 않았다.

### 확인·종료 명령

```powershell
docker compose --profile robot ps -a
docker compose logs --tail 100 ros-master ros-bridge
docker compose --profile robot logs --tail 100 abb-driver
docker compose --profile robot down
```

`bridge` 실패는 Docker/9090/ROS 단계부터 확인한다. `bridge --driver` 불일치는 대상·포트·namespace·프로토콜을 확인한다. 토픽/파라미터가 맞아도 RAPID 응답이 없으면 컨트롤러 태스크와 이벤트 로그를 확인한다. 타임아웃 뒤 자동 재전송은 없다. Docker나 Python 종료가 이미 수락된 로봇 명령을 취소하는 것은 아니다.

## 4. 전체 프로세스와 역할

```text
디자인 담당
  GH Plane·패턴·동작 파라미터
    → src/sand_operation.py의 동작 클래스로 구성
    → data/out_operations.json 저장

RRC 실행 담당(현재 JW)
  같은 JSON → send_to_robot_abb.py의 검증/경로 생성
    → compas_rrc → Docker ROS → 컨트롤러의 기존 RRC RAPID

RobotStudio·현장 담당
  실제와 일치하는 가상 셀/RRC/TCP/workobject 준비
    → 동일 Python 실행기를 가상 컨트롤러에 연결해 시험
    → 실측 설정 반영 후 현장 검증
```

JSON마다 Python이나 별도 RRC 파일을 생성하지 않는다. Python 실행기는 RobotStudio 밖에서 실행된다. 가상 시험은 RobotStudio 가상 컨트롤러가 대상이고, 실물 실행은 GoFa 컨트롤러가 대상이다. 실제 명령이 매번 RobotStudio를 거쳐 가는 구조가 아니다.

JW 전체를 RobotStudio 담당자에게 넘겨 그 PC에서 실행해도 된다. 이 경우 담당자가 config_abb.json의 현장 값을 반영하면 된다. 새 동작이 추가되지 않았다면 사용자가 다시 Python 로직을 고칠 필요는 없다.

## 5. 합칠 때 반드시 맞출 데이터

| 항목 | 제공·확인 담당 | 반영 위치 |
|---|---|---|
| 로봇 모델/RW 버전/가상 셀 | RobotStudio 담당 | 가상 컨트롤러·셀 구성 |
| 실제 접속 포트 위치·IP·RRC 두 포트 | RobotStudio·현장 담당 | gofa.py configure → config_abb.json/.env |
| RAPID RRC 버전·프로토콜·태스크 실행 절차 | RobotStudio·현장 담당 | 기존 설치 확인 및 PC 드라이버 조합 검증 |
| 실제 tooldata 이름, TCP, 공구 하중/무게중심 | 현장 담당 실측·교정 | 컨트롤러 tooldata + execution.tools + coordinates.tcps |
| 모래판 wobjdata 이름·위치·방향 | 현장 담당 실측·교정 | 컨트롤러 wobjdata + execution.workobject |
| 실제 공구/주변물체 형상 | 디자인·현장 담당 | RobotStudio 충돌 모델, 필요 시 GH 모델 교체 |
| 시작 자세·첫 접근·작업 사이 이동·이탈 | 공동 검토 | 검증된 실행 절차·경로 |
| 속도·깊이·작업 범위·기타 공정 조건 | 공동 검토 | GH 파라미터 + config_abb.json limits |
| 동작 종류·입출력 형식 | 디자인 + RRC 담당 | src/sand_operation.py + sand_abb/planner.py |

현재 JSON 계약: 거리 mm, 속도 mm/s, scoop_angle degree. frame/tcp는 `[point, xaxis, yaxis]`. 작업 프레임은 모래판 workobject 기준이다. 현재 동작은 Compaction/Excavation 두 개이고 force_limit은 null만 허용한다. 새 클래스나 필드는 GH 쪽과 ABB planner 양쪽을 함께 구현해야 한다.

GH가 공통 TCP 설정을 읽지만 **이미 저장된 JSON은 자동 변경되지 않는다.** 실제 TCP를 바꾸면 GH를 다시 계산하고 save로 JSON을 다시 내보낸다. 컨트롤러 tooldata와 JSON의 TCP도 실제로 일치하는지 확인한다. SetTool은 공구 이름 선택이며 물리적인 공구 교환이 아니다.

**실물 실행은** 현장 담당자의 셀 준비·검증을 완료한 뒤에만 `execution.enabled`와 `execution.commissioned`를 true로 두고 새 dry-run을 만든다. 가상 시험에서의 허용 상태를 실물 검증으로 간주하지 않는다. 가상 시험 절차는 위 3절을 따른다.

```powershell
python send_to_robot_abb.py --dry-run
```

출력 경로와 `plan_sha256`을 검토한다. **실행 전에** 현장 담당자가 검증된 절차로 현재 TCP를 첫 목표의 위치 1 mm·축 방향 2도 안에 둔다. 기준은 첫 작업의 공구와 지정 workobject이며 첫 목표는 `output/plan.json`의 `plan.operations[0].frames[0]`이다. 자동 시작 위치 접근은 구현하지 않았다. 아래 `REVIEWED_SHA256`을 새 검토 해시로 바꾸고 같은 설정·입력으로 실행한다.

```powershell
python send_to_robot_abb.py --execute --expected-plan-sha256 REVIEWED_SHA256 --acknowledge I_HAVE_REVIEWED_THE_CELL_AND_PATH
```

숫자 범위 검사는 로봇의 IK·충돌·관절 범위·특이점 검증을 대체하지 않는다. 설정이나 JSON을 바꾸면 기존 검토 해시는 무효다.

## 6. 드라이버·설치 상태와 친구에게 전달할 절차

RRC에는 세 부분이 있다.

| 부분 | 현재 상태 | 필요한 조치 |
|---|---|---|
| Python compas_rrc | 2.0.0 설치, 의존성 점검 통과 | 친구 PC는 requirements-tested.txt 설치 |
| Docker ROS 드라이버 | compasrrc/compas_rrc_driver:v1.1.2 설치 | 친구 PC는 Docker Desktop 준비 후 compose pull |
| ABB 컨트롤러의 RAPID RRC | 사진에서 태스크·모듈 존재 확인 | 설치 버전·RW7 호환성·프로토콜·포트·실행 상태 확인 |

실물에는 T_ROB1/T_CTRL/T_RX/T_TX, RRC_Control_Rob, RRC_Control_Ctrl, RRC_Main 등의 코드가 이미 보인다. **새 설치가 필요하다고 판정한 상태가 아니다.** 현재 컨트롤러의 전체 백업·배포 기록에서 RRC 버전과 태스크별 소켓 설정을 확인한다. 사진에 보이는 RRC_Config_Ctrl 등도 참고하되, 모듈 이름만으로 버전·포트가 어느 파일에 있는지 확정할 수는 없다.

컨트롤러 쪽 설치·업데이트가 정말 필요하면 RobotStudio 담당자는 다음 순서로 진행한다.

1. 현재 컨트롤러 전체 백업과 옵션·RW 버전·기존 태스크 설정을 보관한다.
2. 튜터/랩 담당자 또는 COMPAS RRC 유지관리자에게 **OmniCore C30 / GoFa CRB 15000-10/1.52 / RW7.19.1에 맞는 ABB RRC 배포 패키지와 설치 문서**를 받는다. 공개 Python 패키지 설치만으로 RAPID가 설치되지는 않는다.
3. 해당 패키지의 명시된 절차로 모듈·태스크·소켓 설정·필요 옵션을 정확한 가상 컨트롤러에서 먼저 확인한다. 구체 파일명이나 태스크 시작 순서를 기존 IRB 예제에서 추측하지 않는다.
4. 가상 환경에서 프로토콜·포트·PrintText 응답을 검증하고 현재 실물 구성과 차이를 검토한다.
5. 현장 담당자가 해당 RW7용 절차로 적용한 뒤 기존 공구·workobject·교정·안전 설정이 유지됐는지 확인하고 글자 테스트부터 반복한다.

기존 starter의 IRB/RW6 전체 백업을 현재 GoFa/RW7에 복원하지 않는다. EGM 옵션이 있다는 이유로 EGM 드라이버를 추가하지 않는다. 현재 JW는 TCP 소켓 기반 RRC 명령을 사용하며 EGM 스트리밍을 구현하지 않는다. Force Control 옵션 3415-1은 확인됐지만 이 묶음에는 실물 힘 측정·힘 제어 루틴이 없다. 그 작업은 검증된 RAPID 루틴과 Python 명령/응답 형식을 별도로 맞춰야 한다.

기준 자료: [COMPAS RRC 시작 안내](https://compas-rrc.github.io/compas_rrc/latest/getting_started.html), [공식 starter](https://github.com/compas-rrc/compas_rrc_start), [같은 PC 가상 컨트롤러의 Docker 설정](https://github.com/compas-rrc/compas_rrc_start/blob/main/docker/virtual_controller/docker-compose.yml), [ROS 드라이버](https://github.com/compas-rrc/compas_rrc_ros).

ABB RAPID 배포 자료는 제작자가 안내한 초대 저장소를 통해 제공된다. 랩의 기존 GoFa 패키지가 없으면 `rrc@arch.ethz.ch`로 기종·RobotWare·기존 RRC 정보를 전달해 맞는 패키지를 문의할 수 있다. 이 준비 과정에서는 문의 메일을 보내지 않았다. [제작자 설치 자료 안내](https://forum.compas-framework.org/t/where-to-start/1002)
