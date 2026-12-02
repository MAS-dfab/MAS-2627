# Conversation 01: sending the sand design to the ABB robot

Last updated: 2 December 2026, evening
Branch: `sand-group01`
Last commit at that time: `f562c18`
All file paths start from `07_RoboticSandscapes/student_work/group_1/`, unless they say otherwise.

---

## 1. New session: start here

**Instructions for Claude:**

1. Read this whole file first.
2. Check what changed since commit `f562c18`: run `git status` and `git log`. Read `send_to_robot_abb.py`, `settings.json` and `src/sand_operation.py` again. Trust the files over this log.
3. Tell the user in a few lines where things stand.
4. **Ask for the first unfinished task in section 3.** Do not wait for the user to remember it. Then ask the open questions in section 4 that block it.
5. Follow the rules in section 5.
6. When a task is done, ask if you may tick it here and add a line to the log in section 12.

**First thing to ask the user:** "Have you run `examples/rrc_measure_force.py` on the robot? Please send me the printed numbers, or the error."

---

## 2. Where we are now

| Part | Status |
|---|---|
| `send_to_robot_abb.py` | Works on a fake robot: all 96 moves sent |
| Dragging | Works on a fake robot |
| `examples/rrc_measure_force.py` | Works on a fake robot. **Not yet run on the real robot.** |
| Pressing until a force is reached | Planned (section 8). Not written. |
| RobotStudio | **Nothing run yet** |
| Real robot | **Nothing run yet** |

The fake robot only records commands. It cannot check reach, collisions, real force or real motion.

---

## 3. Outstanding tasks

Do them in this order.

### Next: measure force

- [ ] **T1. Run `examples/rrc_measure_force.py` on the robot.** It does not move the robot. Send Claude the printed numbers.
  - Optional first: delete lines 15-20 of that file. They repeat lines 7-12. It works either way.
- [ ] **T2. Check the numbers.** Hang a known weight on the tool. 1 kg should change the force by about 10 N.
- [ ] **T3. Find a useful force.** Press the sand by jogging by hand, and read the force.
- [ ] **T4. Claude shows the code for pressing until a force is reached** (option A, section 8). Needs T1 to T3.
- [ ] **T5. Test T4** on a soft object first, then on sand.

### Before any real movement

- [ ] **T6. Check the tools on the pendant.** `settings.json` uses `t_Compaction`, `t_Excavation` and `t_Dragging`. They were not in the 1 December backup. Write down their positions and directions.
- [ ] **T7. Make the planes match those tools.** See section 7. **This is the biggest danger.**
- [ ] **T8. Measure the sand box.** The stored corner (979.3, -298.5, 699.7) is marked as a placeholder in `MY/abb_send_trial/config.json`.
- [ ] **T9. Measure each tool's weight and balance point.** The 0.5 kg in the backup looks like a placeholder.
- [ ] **T10. Choose where the robot stops for a tool swap.** After digging it stops only 15 mm above the box. The pause is not a safety lock.
- [ ] **T11. Sort the operations by tool in Grasshopper.** Pressing and digging use different physical tools in `settings.json`. The current order needs 11 swaps.
- [ ] **T12. Run everything in RobotStudio.** First change `robot_ip` in `docker/docker-compose.yml`. It points at the **real robot** now.
- [ ] **T13. Run one operation high above the sand.** Keep the emergency stop in hand.
- [ ] **T14. Run one press and one dig in the sand.**

### Files to tidy

- [ ] **T15. Finish the rename.** `07_RoboticSandscapes/src/sand_operation.py` still says `CurveDrag`. Our copy says `Dragging`. Grasshopper uses the first one, so a dragging design saved now will stop our script. The first one is a shared file: ask before changing it.
- [ ] **T16. Check the Grasshopper file for dragging.** It must save the name `Dragging`. Not checked yet.
- [ ] **T17. Origin and swap planes.** `src/sand_operation.py` cannot save them yet. Ask if a new class is wanted.
- [ ] **T18. Optional.** Change the old name in the error text at `src/sand_operation.py` line 134.

---

## 4. Open questions for the user

| # | Question | Blocks |
|---|---|---|
| Q1 | Roughly how much force do you need? Over 50 N rules out option B. | T4 |
| Q2 | Are stop-and-start presses fine, or must they be smooth? | T4 |
| Q3 | May the instructor add a program to the robot? Only needed for option B. | Option B |
| Q4 | Is force only for pressing, or for digging and dragging too? | T4 |
| Q5 | What force makes the robot stop for safety? Ask the instructor. | T5 |
| Q6 | Are the three tools in `settings.json` on the robot? What directions do they have? | T6, T7 |
| Q7 | Where should the robot stop for a tool swap? | T10 |
| Q8 | Should dragging be tilted only by its own `scoop_angle`? | T7 |

---

## 5. Rules for working together

- **Claude does not change scripts.** Claude shows code. The user edits, saves and commits.
- Claude may test copies in a temporary folder.
- Only change files in this project when the user asks for that file.
- Keep `sys.path` pointing at `src`. Do not change it.
- Use plain, short language.
- Never say something works on the robot if it only ran on the fake robot.
- **Give line numbers only after reading the newest saved file.** Give edits from the bottom up, so line numbers stay correct.

---

## 6. How the setup works

1. Grasshopper saves the design to `data/out_operations.json`.
2. `send_to_robot_abb.py` reads the design and `settings.json`.
3. It connects to the robot, and prints the stored tools and sand box position.
4. It waits until a person types `go`.
5. It sends the planes exactly as designed, and shows a progress bar.

| File | What it is for |
|---|---|
| `send_to_robot_abb.py` | Sends the design to the robot |
| `settings.json` | Tool names, sand box name, speeds and switches |
| `src/sand_operation.py` | Turns each operation into planes |
| `data/out_operations.json` | The design |
| `examples/rrc_measure_force.py` | Prints the force. Does not move the robot. |
| `config.json` | Not used by the sending script. Grasshopper still needs it. |
| `docker/docker-compose.yml` | Connects the computer to the robot |

**Current tools in `settings.json`**

| Operation | Name on the pendant | Physical tool |
|---|---|---|
| Compaction (pressing) | `t_Compaction` | compactor |
| Excavation (digging) | `t_Excavation` | shovel |
| Dragging | `t_Dragging` | stump |

The current design has 12 presses and 12 digs (96 planes). No operation uses `force_limit`. If one does, the script stops before connecting.

**Words**

| Word | Meaning |
|---|---|
| TCP | The working point of a tool, and the direction it points |
| Work object | Where the sand box is. All planes are measured from it. |
| Flange | The plate on the robot arm where the tool is mounted |
| Pendant | The robot's handheld screen |
| RRC | The program on the robot that receives our commands |

---

## 7. Biggest danger: tool direction

- The design says "down" is **z**. The stored `t_MAS_Shovel` said "down" is **-y**.
- With that tool, the wrist turns sideways. The flange centre would be about **6 mm above the box top**.
- The stored tool was not wrong. Its axes just had different names.
- **The same can happen with `t_Compaction`, `t_Excavation` and `t_Dragging`. Check them first (T6, T7).**

A tool works with the current design only if its z points out of the tool (down into the sand) and its x points where the design's x points.

These two tools fit the current design by calculation, if the same shovel is used. The flange stays at least 128 mm above the box top:

```
TASK PERS tooldata t_G1_Press:=[TRUE,[[-11.523,11.336,165.106],[0.382683433,0,0,0.923879532]],[0.5,[0,0,50],[1,0,0,0],0,0,0]];
TASK PERS tooldata t_G1_Dig:=[TRUE,[[-29.201,29.014,165.106],[0.369643811,-0.239117618,0.099045761,0.892399101]],[0.5,[0,0,50],[1,0,0,0],0,0,0]];
```

They come from the 1 December backup and `config.json`. They are not measured. They do not fit a compactor or a stump.

---

## 8. Force: what we know and the plan

**What is on the robot (1 December backup)**
- ABB's Force Control option (3415-1) is installed. The sensors are in the joints.
- `RRC_Force_Ctrl`, dated 1 December 2026, sends force readings to Python. It is built to run during moves.
- It was the last repeating job set on the robot, so someone has probably tried it.
- Force Control pushes with at most **50 N** as the robot is set now.

**What RRC cannot do**
- Python cannot stop a move halfway. Even `rrc.Stop` waits its turn.
- Other RRC moves wait while a custom force program runs.

| Option | How | Change the robot? | Feasible? |
|---|---|---|---|
| **A. Small steps** | Move 1 mm, read force, repeat | No | Likely. **Start here.** |
| **B. Robot presses by itself** | One custom program on the robot | Yes, with the instructor | Likely, but more work |
| **C. Python stops a long move** | Watch the force, then stop | - | No |

**Plan for option A**
1. Go to the sand surface. Save the reading as zero.
2. Move down 1 mm, wait, and read the force.
3. Stop at `force_limit` **or** at `depth`, whichever comes first.
4. Lift out.

`force_limit` is already saved in the design file. `depth` becomes the deepest allowed point.

**Not known yet**
- How accurate and fast the readings are.
- Whether the readings must be calibrated. The manual is unclear for this robot.
- What force triggers a safety stop.
- Option B turns off normal collision detection while pressing.

Source: ABB manual 3HAC083267, "Force control Standard for GoFa".

---

## 9. Decisions

| Topic | Decision |
|---|---|
| Tools and sand box | Use the ones stored on the robot, by name |
| `config.json` | Not used by the sending script |
| Where tool names are written | In `settings.json`, one per operation type |
| Changing tools | Same physical tool: switch and carry on. Different tool: pause for a person. |
| Plane directions | Sent exactly as designed. No shovel rules in the script. |
| Safe planes | Come from `sand_operation.py`, using `safe_height` from Grasshopper |
| `sand_operation.py` | The script uses the copy in `group_1/src` |
| Type `go` before moving | Keep |
| Slow turns | Keep, at most 20 degrees per second |
| One move at a time | On, can be switched off in `settings.json` |
| First move | Joint move, can be switched to a straight line |
| Progress bar | Added |
| Robot lights | Skipped |
| Force | Start with option A. Recommended by Claude, waiting for the user to confirm. |

---

## 10. What we learned

**Robot**
- A move only reports back if you ask with `rrc.FeedbackLevel.DONE`. Otherwise `send()` gives back `None`.
- Ctrl+C does not stop the robot. It finishes the moves it already has. **Use the emergency stop.**
- `speed` limits travel, not turning. A turn on the spot can reach 500 degrees per second.
- Acceleration is in % of the maximum, not mm/s2.
- Feedback level `10001` makes the robot reply with the stored numbers of a tool or work object.
- Asking for those numbers also **switches that tool or work object on**.

**Tools**
- Too deep by 3 mm: add 3 to the tool's z. Too high by 3 mm: subtract 3. Only true if the tool points straight down and the box position is right.
- The `t_MAS_Shovel` point appears to be the tips of the teeth. The flat area is 25 mm away, according to `config.json`.

**Files**
- There are two copies of `sand_operation.py`. Grasshopper uses `07_RoboticSandscapes/src`. The script uses `group_1/src`. **Change both together.**
- `.gitignore` does not hide a file that git already tracks. `config.json` is tracked.
- JSON has no comments. Use names starting with `_` for notes.
- In JSON, write `true` and `false` without quotes. `"false"` counts as true.

---

## 11. Mistakes and how to spot them

| Mistake | What happened | Fix |
|---|---|---|
| No feedback asked for | Crashed after sending 3 moves | Add `rrc.FeedbackLevel.DONE` |
| Typo `quarternion` | Crashed before any move | `quaternion` |
| Typo `math_degrees` | Would crash | `math.degrees` |
| Code indented too far inside `if new_tcp != tcp:` | Only the first operation ran, but it said all 24 were done | Move it one level left |
| Names in the script and `settings.json` did not match | Stopped with a `KeyError` | Use the same names |
| `CurveDrag` renamed in one file only | A dragging design stopped before connecting | Rename it everywhere (T15, T16) |
| Script not saved before asking for line numbers | The line numbers were wrong | Save first |
| Code block pasted twice | Harmless here | Delete one |

**Corrections to Claude's own advice**
- Claude said the stored tool was probably wrong. Its axes only had different names.
- Claude said to change the `src` path. It was not needed once dragging was added to `OPERATIONS`.
- Claude said to set the work object again before moving. It was already on. The extra line only makes it easier to see.

---

## 12. Log

| When (2 Dec 2026) | What happened |
|---|---|
| Afternoon | Checked the first script. Found the missing feedback and the tool direction problem. |
| Afternoon | Decided to use the tools stored on the robot, not `config.json`. |
| Afternoon | Moved the settings to `settings.json`. Made the script shorter. |
| 18:06 | User saved the new script. Typos and wrong indentation found. |
| 18:18 | User fixed them. All 96 moves sent on the fake robot. |
| 18:20 | First version of this file. |
| Commit `e50dd41` | Dragging, `settings.json` and the new script committed. |
| Evening | Checked the robot backup for force. Found Force Control and `RRC_Force_Ctrl`. Chose option A to try first. |
| 18:39 | User saved `examples/rrc_measure_force.py`. It passes on the fake robot. |
| Commit `f562c18` | Script tidied and force test committed. The plan is to run it on 3 December. |
| End of session | Rewrote this file for handover. **Not committed yet.** |
