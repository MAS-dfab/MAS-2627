"""Plan by default. Hardware execution requires deliberate commissioning and review."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

from sand_abb.planner import build_plan, load_json

HERE = Path(__file__).resolve().parent


def fingerprint(config, plan):
    data = json.dumps({"config": config, "plan": plan}, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def write_outputs(folder, config, plan):
    folder.mkdir(parents=True, exist_ok=True)
    digest = fingerprint(config, plan)
    (folder / "plan.json").write_text(json.dumps({"plan_sha256": digest, "plan": plan},
                                                indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with (folder / "frames.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["operation", "type", "tool", "target", "speed_mm_s", "workobject",
                         "x_mm", "y_mm", "z_mm", "xx", "xy", "xz", "yx", "yy", "yz"])
        for operation in plan["operations"]:
            for i, frame in enumerate(operation["frames"]):
                writer.writerow([operation["index"], operation["type"], operation["tool"], i,
                                 operation["speed_mm_s"], plan["workobject"]] + sum(frame, []))
    return digest


def execution_gate(config, plan, expected_digest, acknowledge):
    if config["execution"]["enabled"] is not True or config["execution"]["commissioned"] is not True:
        raise ValueError("Execution disabled: enabled and commissioned must both be true after cell commissioning.")
    if "REPLACE" in config["connection"]["controller_ip"]:
        raise ValueError("Replace and verify the controller address in config and Docker .env first.")
    if acknowledge != "I_HAVE_REVIEWED_THE_CELL_AND_PATH":
        raise ValueError("Execution requires --acknowledge I_HAVE_REVIEWED_THE_CELL_AND_PATH.")
    if expected_digest != fingerprint(config, plan):
        raise ValueError("--expected-plan-sha256 must match a fresh reviewed dry-run with this exact configuration.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=HERE / "config_abb.json")
    parser.add_argument("--operations", type=Path,
                        default=HERE / "data/out_operations.json")
    parser.add_argument("--output", type=Path, default=HERE / "output")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Default; no COMPAS RRC imports or network.")
    mode.add_argument("--execute", action="store_true", help="FUTURE hardware execution; sends robot commands.")
    parser.add_argument("--expected-plan-sha256")
    parser.add_argument("--acknowledge")
    args = parser.parse_args(argv)
    try:
        config = load_json(args.config)
        plan = build_plan(config, load_json(args.operations))
        if args.execute:
            execution_gate(config, plan, args.expected_plan_sha256, args.acknowledge)
        digest = write_outputs(args.output, config, plan)
        print(json.dumps({"mode": "EXECUTE" if args.execute else "OFFLINE_DRY_RUN",
                          "plan_sha256": digest, "summary": plan["summary"]}, indent=2))
        if not args.execute:
            print("No robot connection or commands. Review output/plan.json and frames.csv.")
            return 0
        # Deliberately unreachable from default/dry-run or rejected configurations.
        from sand_abb.rrc_adapter import execute_live
        execute_live(config, plan)
        return 0
    except (Exception, KeyboardInterrupt) as error:
        print("FAILED: {}".format(error), file=sys.stderr)
        if args.execute:
            print("If execution began, controller state is UNKNOWN. Use the cell's stop procedure; "
                  "do not retry or assume disconnect stopped motion.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
