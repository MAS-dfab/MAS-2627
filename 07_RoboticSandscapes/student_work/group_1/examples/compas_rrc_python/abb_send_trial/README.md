# Sending the sand design to the GoFa (compas_rrc)

Same steps as `../send_to_robot.py`, but for the ABB GoFa. The tool is `t_MAS_Shovel` for both operations.

| File | What it does |
|---|---|
| `send_to_robot.py` | Reads the design and moves the robot |
| `config.json` | Sand box position, tool, home position, robot addresses |
| `make_rapid.py` | Writes `MAS_Sand_Scoop.modx` from the config |
| `MAS_Sand_Scoop.modx` | Tool and sand box for RobotStudio and the robot |
| `docker-compose.yml` | Connects Python to the robot; the virtual/real switch is here |

The design comes from `../data/out_operations.json`. The TCPs come from `../config.json`, which Grasshopper also reads.

## Set up once

1. Fill in `home_joints` in `config.json`: a pose above the box, shovel pointing down.
2. Run `python make_rapid.py`. Run it again after any change to the box or the TCPs.
3. Load `MAS_Sand_Scoop.modx` into task `T_ROB1`. It replaces the module with the same name, so keep a copy of the old one.
4. Virtual robot only: in `RRC_Config_Ctrl` (task `T_CTRL`), set `b_RRC_AutoIPAddress:=TRUE` and restart. The backup has it fixed to the real robot's address.

## Run

1. In Grasshopper (`../design.gh`), press save.
2. Start RRC on the robot: PP to Main, then Play.
3. Stop any other RRC Docker setup (it uses the same port 9090), then run `docker compose up -d` in this folder.
4. Run `python send_to_robot.py` in the `mas26_t1` environment.

**Ctrl+C is not an emergency stop.** The robot still finishes the operation it already has. Use the FlexPendant or the emergency stop.

## Switch to the real robot

1. Measure the box, the TCPs and the tool weight. Put them in the config files, then set `measured` to `true`.
2. Repeat steps 2 and 3 of "Set up once" on the real robot.
3. Change the `SWITCH ROBOT` line in `docker-compose.yml`, then run `docker compose up -d` again.
4. Run the script and type `real` when it asks.

Never load the RobotStudio version of `RRC_Config_Ctrl` on the real robot.

## Good to know

- The script stops before moving if the tool or box on the controller differs from the config.
- The scoop turns at 20 degrees per second at most. The teeth drift by up to 0.9 mm during a 30 degree scoop.
- Force is not controlled. The script refuses designs with a `force_limit`.
- It does not check for collisions or reach. Watch a full run in RobotStudio first.
