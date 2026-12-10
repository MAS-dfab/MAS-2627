---
paths:
  - "**/*.py"
---
# Code rules for group_1 / group_1 코드 규칙

Read by Claude Code (loads with `.py` files, and by the pointer in `CLAUDE.md`) and by Codex (pointer in `AGENTS.md`). This is the only copy: change it here.
Claude Code(`.py` 파일과 함께, 그리고 `CLAUDE.md`의 안내로)와 Codex(`AGENTS.md`의 안내로)가 읽습니다. 유일한 사본이므로 여기서만 수정하세요.

## 1. How to propose a change / 변경 제안 방법
1. Say in one or two plain sentences what changes and why. / 무엇을 왜 바꾸는지 한두 문장으로.
2. Give the code as **whole blocks or by their exact text**, never only by line number (line numbers shift after the first edit). / 코드는 **블록 전체나 정확한 텍스트**로, 줄 번호만으로 주지 않기.
3. Say exactly where it goes: file, or GH group + component name, and for GH: new inputs/outputs, their access (item / list / tree), type hint (No Type Hint, so geometry is not passed as an id), the slider/panel/value list that feeds them, faint wires, which group the new objects join. / 정확한 위치: 파일, 또는 GH 그룹 + 컴포넌트 이름; GH는 새 입력/출력, access(item / list / tree), type hint, 연결할 슬라이더/패널, faint 와이어, 그룹.
4. Show the test: the same inputs before and after (counts, targets, a fake robot run), and say what is not tested. / 테스트를 보여 주기: 변경 전후 같은 입력(개수, 타깃, 가짜 로봇), 테스트하지 않은 것도 밝히기.
5. One change at a time; ask before the next. When something is a design choice, offer 2-4 options with a recommendation. / 한 번에 하나씩; 디자인 선택은 2-4개 옵션과 추천안.

## 2. Style the code must follow / 코드 스타일 (see `MY/conversations/progress_debrief.md` section 5)
- GH components: **plain script** (no `Script_Instance` class), inputs by name, outputs as variables, a function only if used twice. / 단순 스크립트, 클래스 없음.
- **Numbered sections + one short comment per step** saying what it is for; no long docstrings or input-list headers. / 번호 섹션 + 단계마다 짧은 주석.
- **Lean**: few lines; checks only where a wrong value could cause real harm (robot safety, bounds, angles). / 간결하게; 꼭 필요한 검사만.
- **No hard-coded design values**: every value is an external slider, panel (`start,end`), value list or Graph Mapper; English labels with units, e.g. `Depth [mm]`. / 디자인 값은 모두 외부 입력.
- Frames in the box work object `ob_MAS_Sandbox`; surface frame z points **into** the sand; mm, mm/s, degrees. / 좌표와 단위.
- New motions: a class in `src/sand_operation_abb.py` (subclass of `Stamp` with `get_poses()`, or of `CarveStation` with `poses(index)`), registered in `OPERATIONS` / `STATIONS`, plus a free character in Curve operations (`MOTIONS` letters, `STATIONS` digits). Keep `to_dict` / `from_dict` working (the sender reads the JSON). / 새 동작은 라이브러리 클래스 + 등록 + 문자.
- Tools: modelled in flange coordinates (origin = flange face, +Z to the tip, mm), blade tip at z 135 for the shared TCPs. / 툴 모델 규칙.
