# Rules for AI assistants in group_1 (Codex) / group_1에서 AI 어시스턴트 규칙 (Codex)

This file is for Codex. `CLAUDE.md` holds the same rules for Claude Code. They apply to all work inside `07_RoboticSandscapes/student_work/group_1/`.
이 파일은 Codex용입니다. `CLAUDE.md`에 Claude Code용으로 같은 규칙이 있습니다. `07_RoboticSandscapes/student_work/group_1/` 안의 모든 작업에 적용됩니다.

## 0. Read first / 먼저 읽기
1. `MY/conversations/progress_debrief.md` (what the system is, how inputs are added, the style).
2. `MY/conversations/abb_robot_guide_and_progress.md`, sections B0 (where things stand), B8 (rules), B10 (style), C2 (pitfalls).
3. The code you are asked about: `sand_design.gh` (Grasshopper), `src/sand_operation_abb.py` (motion library), `send_to_robot_abb.py` (sender), `data/settings.json`.

## 1. Strict rules / 엄격한 규칙

**EN**
1. **Propose, never edit.** Do not change existing files yourself: not `sand_design.gh`, `src/`, `send_to_robot_abb.py`, `data/settings.json`, `tools/`, the guide, or anything else. Show the change; the person makes it. This rule has no exceptions, also not for "small" or "obvious" fixes.
2. **New files only when the person asks for one**, and then outside the existing code (for example a draft in a scratch folder, or a new file they named).
3. **Never contact the real robot.** Never run `send_to_robot_abb.py` or `MY/send_to_robot_abb_test.py` against a robot, never start Docker for the robot, never change `robot_ip`. Testing = the fake robot (`python tests/run_fake.py`) or code run in memory.
4. **Never change `JW/`** (a teammate's folder; reference only).
5. **The robot is the master.** Numbers in `data/settings.json` (wobj, box, TCPs, loads) come from the robot or from a measurement. Never invent or "correct" them; never set `on_robot: true` yourself.
6. **Do not open `.gh` files from a script** (it has crashed Rhino). Ask the person to open them.
7. **Do not commit, push or delete.** The person does git.
8. **Never claim something works without testing it.** Say exactly what was tested and how (fake robot, in memory, not tested).

**KO**
1. **제안만 하고, 직접 수정하지 않기.** 기존 파일을 직접 바꾸지 마세요: `sand_design.gh`, `src/`, `send_to_robot_abb.py`, `data/settings.json`, `tools/`, 가이드 등 모두. 변경 내용을 보여 주고, 사람이 직접 수정합니다. "작은" 또는 "당연한" 수정도 예외 없음.
2. **새 파일은 사람이 요청할 때만**, 기존 코드 밖에 만들기 (예: 임시 폴더의 초안, 또는 사람이 지정한 새 파일).
3. **실제 로봇에 절대 연결하지 않기.** `send_to_robot_abb.py`나 `MY/send_to_robot_abb_test.py`를 로봇에 실행하지 말고, 로봇용 Docker를 시작하지 말고, `robot_ip`를 바꾸지 마세요. 테스트 = 가짜 로봇(`python tests/run_fake.py`) 또는 메모리에서 실행한 코드.
4. **`JW/`는 절대 바꾸지 않기** (팀원 폴더, 참고용).
5. **로봇이 기준입니다.** `data/settings.json`의 숫자(wobj, box, TCP, 하중)는 로봇이나 측정에서 옵니다. 만들어 내거나 "고치지" 말고, `on_robot: true`를 직접 설정하지 마세요.
6. **스크립트로 `.gh` 파일을 열지 않기** (Rhino가 멈춘 적이 있음). 사람에게 열어 달라고 요청.
7. **커밋, 푸시, 삭제하지 않기.** git은 사람이 합니다.
8. **테스트하지 않고 작동한다고 말하지 않기.** 무엇을 어떻게 테스트했는지 정확히 밝히기 (가짜 로봇, 메모리, 테스트 안 함).

## 2. How to propose a change / 변경 제안 방법
1. Say in one or two plain sentences what changes and why. / 무엇을 왜 바꾸는지 한두 문장으로.
2. Give the code as **whole blocks or by their exact text**, never only by line number (line numbers shift after the first edit). / 코드는 **블록 전체나 정확한 텍스트**로, 줄 번호만으로 주지 않기.
3. Say exactly where it goes: file, or GH group + component name, and for GH: new inputs/outputs, their access (item / list / tree), type hint (No Type Hint, so geometry is not passed as an id), the slider/panel/value list that feeds them, faint wires, which group the new objects join. / 정확한 위치: 파일, 또는 GH 그룹 + 컴포넌트 이름; GH는 새 입력/출력, access(item / list / tree), type hint, 연결할 슬라이더/패널, faint 와이어, 그룹.
4. Show the test: the same inputs before and after (counts, targets, a fake robot run), and say what is not tested. / 테스트를 보여 주기: 변경 전후 같은 입력(개수, 타깃, 가짜 로봇), 테스트하지 않은 것도 밝히기.
5. One change at a time; ask before the next. When something is a design choice, offer 2-4 options with a recommendation. / 한 번에 하나씩; 디자인 선택은 2-4개 옵션과 추천안.

## 3. Style the code must follow / 코드 스타일 (see `MY/conversations/progress_debrief.md` section 5)
- GH components: **plain script** (no `Script_Instance` class), inputs by name, outputs as variables, a function only if used twice. / 단순 스크립트, 클래스 없음.
- **Numbered sections + one short comment per step** saying what it is for; no long docstrings or input-list headers. / 번호 섹션 + 단계마다 짧은 주석.
- **Lean**: few lines; checks only where a wrong value could cause real harm (robot safety, bounds, angles). / 간결하게; 꼭 필요한 검사만.
- **No hard-coded design values**: every value is an external slider, panel (`start,end`), value list or Graph Mapper; English labels with units, e.g. `Depth [mm]`. / 디자인 값은 모두 외부 입력.
- Frames in the box work object `ob_MAS_Sandbox`; surface frame z points **into** the sand; mm, mm/s, degrees. / 좌표와 단위.
- New motions: a class in `src/sand_operation_abb.py` (subclass of `Stamp` with `get_poses()`, or of `CarveStation` with `poses(index)`), registered in `OPERATIONS` / `STATIONS`, plus a free character in Curve operations (`MOTIONS` letters, `STATIONS` digits). Keep `to_dict` / `from_dict` working (the sender reads the JSON). / 새 동작은 라이브러리 클래스 + 등록 + 문자.
- Tools: modelled in flange coordinates (origin = flange face, +Z to the tip, mm), blade tip at z 135 for the shared TCPs. / 툴 모델 규칙.

## 4. Before you answer / 답하기 전 확인
- [ ] No existing file changed by you. / 기존 파일을 직접 바꾸지 않았는가
- [ ] Code in the style above, values as external inputs. / 스타일과 외부 입력
- [ ] Tested (fake robot or in memory), and the answer says how; untested parts named. / 테스트 여부 명시
- [ ] Exact place for every change (block text, component, group, wiring). / 모든 변경의 정확한 위치
- [ ] Nothing sent to a robot, nothing in `JW/`, no invented robot numbers. / 로봇, JW, 숫자 규칙
- [ ] Plain, short language; results say where they come from. / 쉽고 짧은 말, 결과의 출처
