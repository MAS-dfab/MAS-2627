# Conversation 01: sending the sand design to the ABB robot

Date: 2 December 2026
Script: `send_to_robot_abb.py`

## Where we are now

- The saved script (18:18) sends all 96 moves of the current design **to a fake robot**.
- The fake robot only records commands. It cannot check reach, collisions or real motion.
- **Nothing has been run in RobotStudio or on the real robot yet.**
- **Dragging does not work yet.** `CurveDrag` was renamed `Dragging` in `src/sand_operation.py` only. See "Still to do", item 4.
- **Do not run the current design with `t_MAS_Shovel`.** See "Biggest danger" below.

## How the script works

1. It reads the design from `data/out_operations.json`, which Grasshopper saves.
2. It reads the names and speeds from `settings.json`.
3. It connects to the robot and prints the stored tools and sand box position.
4. It waits until a person types `go`.
5. It sends the planes exactly as designed, and shows a progress bar.

| File | What it is for |
|---|---|
| `send_to_robot_abb.py` | Sends the design to the robot |
| `settings.json` | TCP names, sand box name, speeds and switches |
| `src/sand_operation.py` | Turns each operation into planes |
| `data/out_operations.json` | The design |
| `config.json` | Not used by this script. Grasshopper still needs it. |

## Words we use

| Word | Meaning |
|---|---|
| TCP | The working point of a tool, and the direction it points |
| Work object | Where the sand box is. All planes are measured from it. |
| Flange | The plate on the robot arm where the tool is mounted |
| Pendant | The robot's handheld screen |
| RRC | The program on the robot that receives our commands |

## Biggest danger: the shovel direction

- The design says "down" is **z**. The stored `t_MAS_Shovel` says "down" is **-y**.
- If sent like this, the wrist turns sideways. The flange centre would be about **6 mm above the box top**.
- The stored tool is not wrong. Its axes just have different names from the design.

**Suggested fix:** make two new tools on the robot. Then the current design needs no changes.

```
TASK PERS tooldata t_G1_Press:=[TRUE,[[-11.523,11.336,165.106],[0.382683433,0,0,0.923879532]],[0.5,[0,0,50],[1,0,0,0],0,0,0]];
TASK PERS tooldata t_G1_Dig:=[TRUE,[[-29.201,29.014,165.106],[0.369643811,-0.239117618,0.099045761,0.892399101]],[0.5,[0,0,50],[1,0,0,0],0,0,0]];
```

- By calculation, the flange then stays at least 128 mm above the box top.
- These numbers come from the robot backup of 1 December and from `config.json`. **Measure the real shovel first.**
- The weight (0.5 kg) and balance point (0, 0, 50) look like placeholders. Wrong values can cause false collision stops.
- Do not overwrite `t_MAS_Shovel`, because other people may use it. Ask the instructor first.

## Decisions

| Topic | Decision |
|---|---|
| TCPs and sand box | Use the ones stored on the robot, by name |
| `config.json` | Not used by the sending script |
| Where TCP names are written | In `settings.json`, one per operation type |
| Changing TCP | Same physical tool: switch and carry on. Different tool: pause for a person to swap it. |
| Plane directions | Sent exactly as designed. No shovel rules in the script. |
| Safe planes | Come from `sand_operation.py`, using `safe_height` from Grasshopper |
| `sand_operation.py` | Use the copy in `group_1/src`. Do not change the path. |
| Type `go` before moving | Keep |
| Slow turns | Keep, at most 20 degrees per second |
| One move at a time | On, but can be switched off |
| First move | Joint move, but can be switched to a straight line |
| Progress bar | Added |
| Robot lights | Skipped |
| Who edits and commits | The user. Claude only shows code. |

## What we learned

**About the robot**
- A move only reports back if you ask with `rrc.FeedbackLevel.DONE`. Otherwise `send()` gives back `None`.
- Ctrl+C does not stop the robot. It finishes the moves it already has. **Use the emergency stop.**
- `speed` limits travel, not turning. A turn on the spot can reach 500 degrees per second.
- Acceleration is in % of the maximum, not mm/s2.
- Feedback level `10001` makes the robot reply with the stored numbers of a tool or work object.
- Asking for those numbers also **switches that tool or work object on**.

**About TCPs**
- Too deep by 3 mm: add 3 to the tool's z. Too high by 3 mm: subtract 3. This only works if the shovel points straight down and the box position is right.
- The stored shovel point appears to be the tips of the teeth. The flat pressing area is 25 mm away, according to `config.json`.

**About the files**
- `.gitignore` does not hide a file that git already tracks. `config.json` is tracked.
- JSON has no comments. Use names starting with `_` for notes.
- In JSON, write `true` and `false` without quotes. `"false"` counts as true.

## Mistakes we made and how to spot them

| Mistake | What happened | Fix |
|---|---|---|
| No feedback asked for | Crashed after sending 3 moves | Add `rrc.FeedbackLevel.DONE` |
| Typo `quarternion` | Crashed before any move | `quaternion` |
| Typo `math_degrees` | Would crash | `math.degrees` |
| Code indented too far inside `if new_tcp != tcp:` | Only the first operation ran, but it said all 24 were done | Move it one level left |
| Names in script and `settings.json` did not match | Stopped with a `KeyError` | Use the same names in both |
| `CurveDrag` renamed `Dragging` in one file only | A dragging design stops before connecting | Rename it everywhere, see "Still to do" item 4 |
| Script not saved before asking for line numbers | The line numbers were wrong | Save first |

**Corrections to Claude's own advice**
- Claude first said the stored tool was probably wrong. It was only named differently.
- Claude told the user to change the `src` path. This was not needed once curve dragging was added to the `OPERATIONS` list in `src/sand_operation.py`.
- Claude said the work object should be set again before moving. It is already on, because printing it switches it on. An extra line only makes this easier to see.

## Still to do

**In the script (small)**
1. `wait()` is there twice, at lines 64-70 and 105-111. They are the same, so it works. Delete one.
2. Optional: add `abb.send(rrc.SetWorkObject(WOBJ))` above line 125, so it is clear.
3. Optional: the comments at lines 15-16 still mention the old UR robot, and `Point` at line 6 is not used.

**In the other files**
4. Finish renaming `CurveDrag` to `Dragging`. Change it in `settings.json`, in `07_RoboticSandscapes/src/sand_operation.py`, and in the Grasshopper file that saves dragging designs. Or keep the name `CurveDrag` everywhere.
   - `load_tcps` is now turned off in `group_1/src`. This is fine: the new script does not use it. The old UR script and Grasshopper use the other copy.
5. There are two copies of `sand_operation.py`. Grasshopper uses `07_RoboticSandscapes/src`, and the script uses `group_1/src`. **Change both together.** Otherwise the preview and the robot can do different things.
6. Origin planes and swap planes cannot be saved yet. `sand_operation.py` only knows pressing, digging and dragging.

**Before the real robot**
7. Agree on the two new tools with the instructor. Measure the shovel, then put their names in `settings.json`.
8. Measure the sand box. The stored corner (979.3, -298.5, 699.7) is marked as a placeholder in `MY/abb_send_trial/config.json`.
9. Group the operations by tool in Grasshopper. If pressing and digging used different physical tools, the current order would need 11 swaps.
10. Decide where the robot stops for a swap. After digging it stops only 15 mm above the box. The pause is not a safety lock.
11. Run everything in RobotStudio. In `docker/docker-compose.yml`, switch `robot_ip` to the virtual robot first.
12. Run one operation high above the sand, with the emergency stop in hand.
13. Run one press and one dig in the sand.

## Open questions

1. Will `t_G1_Press` and `t_G1_Dig` be used, or other tools?
2. Dragging has its own tilt. `t_G1_Dig` adds another 30 degrees. Is that wanted?
3. Will there be different physical tools, or only the shovel?
4. Does the robot's own light ring allow colour changes? No signal for it was found in the backup. Ask the instructor if this is needed later.
