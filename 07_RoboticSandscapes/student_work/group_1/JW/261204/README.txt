STAMP STUDIO / 통합 스탬프 작업

OPEN / 열 파일
261204_Stamp_Studio.gh

1. Select Single or Quad in the tool selector.
   도구 선택에서 Single(헤드1개) / Quad(헤드4개)를 선택합니다.
2. Set the grid and motion, then inspect the current path and preview.
   그리드·동작을 조절하고 현재 경로와 미리보기를 확인합니다.
   Single uses Stamp1 at every site. Quad uses the existing stamp assignment/attractors.
   Single은 모든 점에1번을 사용합니다. Quad는 스탬프 배정·어트랙터를 사용합니다.
3. Press Export JSON. The selected job replaces data/out_operations.json.
   Export JSON을 누르면 선택한 도구의 작업이 같은 JSON 파일에 저장됩니다.
   Changing the selector/sliders or saving the GH does NOT update the JSON by itself.
   선택·슬라이더 변경이나 GH 저장만으로 JSON이 갱신되지는 않습니다.

SHARE / 팀원에게 전달
Send this WHOLE folder: GH, src/, tools/, data/, robot_job.py, requirements.txt and this README.
이 폴더 전체를 전달하세요. src/의 버전 번호가 붙은 파일도 실제로 사용하는 필수 모듈입니다.
There is one exported job JSON. It contains the selected mode, operation recipes, tool IDs,
model contact references, full contact/mount target poses, speed and model/source hashes.
JSON 하나에 모드·동작·도구 번호·기준면·전체 경로·속도·파일 일치 정보가 함께 들어갑니다.
Move or rename the outer folder freely; keep its internal structure together.
최상위 폴더의 이름·위치를 바꿔도 내부 구조를 함께 유지하면 됩니다.
Model path panels are relative to tools/: single/... or quad/....
모델 경로 패널은 tools/ 기준 상대경로입니다. 사용자별 C:\... 경로를 넣을 필요가 없습니다.

CHECK / 전달 JSON 확인
Rhino8/Grasshopper is needed for the GH. A separate Python can run the offline reader:
GH에는 Rhino8/Grasshopper가 필요합니다. 별도 Python에서는 아래 검증기를 실행할 수 있습니다.
  python -m pip install -r requirements.txt
  python robot_job.py
Run from this folder, or give robot_job.py the full JSON path.
The reader checks the selected mode, class/model files and reconstructed frames. It sends nothing.
검증기는 모드·파일·좌표 일치만 확인하며 로봇에 연결하거나 명령을 보내지 않습니다.

TEAM INTEGRATION / 팀원 코드 연결
The SAME reader works for both modes:
  from robot_job import load_job
  job = load_job()  # defaults to this folder's data/out_operations.json
  mode = job["tool_mode"]  # "single" or "quad"
  for target in job["targets"]:
      tool_key = (mode, target["tool_id"])
      contact = target["contact_frame"]       # COMPAS Frame in sandbox coordinates
      mount = target["model_mount_frame"]      # COMPAS Frame in sandbox coordinates
      speed = target["speed_mm_s"]

Map the controller tool/calibration by (mode, tool_id), not just the class MultiToolStamp.
컨트롤러 TCP 선택은 클래스 이름 하나가 아니라 (single/quad, 스탬프 번호)로 구분해야 합니다.
The JSON is our job format, NOT a RobotStudio-native import format or executable RAPID.
확인된 기존 팀 송신기는 MultiToolStamp와 이 매핑을 아직 지원하지 않아 연결 작업이 필요합니다.
The teammate's newer afternoon code was unavailable; compare that version before execution.

COORDINATES / 좌표 기준
Positions:mm; speed:mm/s; serialized quaternion order:w,x,y,z.
T_A_B expresses frameB in frameA; with column vectors p_A=T_A_B*p_B.
B=robotbase, S=sandbox, F=physicalflange, M=modelmount, C=selectedcontact.
Provided: T_S_C = T_S_M * T_M_C.
After physical calibration: T_B_F = T_B_S * T_S_M * inverse(T_F_M).
For a calibrated contact tool: T_F_C = T_F_M * T_M_C, then use T_S_C with workobjectS.
The model mount is NOT the measured robot flange. Do not apply WOBJ/TCP offsets twice.
모델 마운트는 실측 플랜지가 아닙니다. 작업좌표·TCP 오프셋을 중복 적용하지 마세요.

BEFORE ROBOT EXECUTION / 실제 실행 전
Use the physically mounted assembly's measured workobject, flange/mount/contact calibration
and whole-tool load; verify start/home/return, IK, station collisions and controller interpolation.
실제 장착 도구에 맞는 작업좌표·TCP·하중을 측정하고 시작/복귀·관절 해·전체 충돌을 확인하세요.
Single's support/connector is provisional test CAD and must match actual hardware before commissioning.
단일 헤드의 지지·연결부는 임시 테스트 형상입니다. 실제 제작 도구와 먼저 일치시켜야 합니다.
Approach/press/retract and supplied inter-stamp targets are included; current-pose->first-target and
final->home are not inferred. Model-mount interpolation may differ from contact-TCP interpolation.
두 모드 모두 tcp_calibrated=false / robot_execution_supported=false를 유지합니다.
No robot was connected or executed. / 로봇 연결·실행은 하지 않았습니다.
