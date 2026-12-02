"""JW RRC onboarding. Default local check; only hello --send sends PrintText."""
import argparse
import importlib.metadata
import json
import shutil
import sys
from pathlib import Path

from sand_abb.connection import env_values, render_env, validate_connection, driver_metadata, require_driver
from sand_abb.planner import load_json

ROOT = Path(__file__).resolve().parent
CONFIG_FILE = ROOT / "config_abb.json"
ENV_FILE = ROOT / ".env"
TEXT = "GoFa RRC connection check"


def emit(value):
    print(json.dumps(value, ensure_ascii=True, indent=2))


def load_config():
    return load_json(CONFIG_FILE)


def write_atomic(path, content):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(path)


def check_env(config):
    if not ENV_FILE.exists():
        raise ValueError("No .env yet. Run configure with the confirmed target, or export-env.")
    actual = {}
    for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep or key in actual:
            raise ValueError("Invalid or duplicate .env key: " + key)
        actual[key] = value
    if actual != env_values(config):
        raise ValueError(".env differs from config_abb.json. Run export-env and recreate the Docker services.")


def configure(args):
    config = load_config()
    config["connection"].update(controller_ip=args.robot_ip,
        robot_streaming_port=args.streaming_port, robot_state_port=args.state_port,
        robot_namespace=args.namespace, rosbridge_port=args.bridge_port)
    config["connection"] = validate_connection(config)
    # Switching the target invalidates earlier commissioning/execution permission.
    config["execution"].update(enabled=False, commissioned=False)
    env_text = render_env(config)
    write_atomic(CONFIG_FILE, json.dumps(config, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    write_atomic(ENV_FILE, env_text)
    emit({"saved": [str(CONFIG_FILE), str(ENV_FILE)], "settings": env_values(config),
          "execution_enabled": False, "network_connections": 0,
          "next": "Recreate Docker services after a setting change; check bridge --driver before sending."})


def export_env():
    config = load_config()
    write_atomic(ENV_FILE, render_env(config))
    emit({"saved": str(ENV_FILE), "network_connections": 0,
          "next": "Recreate Docker services after a setting change, then check bridge --driver."})


def local_check():
    config = load_config()
    c = validate_connection(config, require_target=False)
    versions = {}
    for package in ("compas", "compas_rrc", "compas_fab", "roslibpy"):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = "NOT_INSTALLED"
    try:
        validate_connection(config)
        target_status = "CONFIGURED_NOT_LIVE_VERIFIED"
    except (ValueError, TypeError):
        target_status = "NOT_CONFIGURED"
    env_status = "NOT_GENERATED"
    if ENV_FILE.exists():
        check_env(config)
        env_status = "MATCHES_JSON"
    emit({"mode": "LOCAL_ONLY", "python": sys.executable, "packages": versions,
          "docker_executable": shutil.which("docker"), "connection_settings": c,
          "target_status": target_status, "env_status": env_status,
          "robot_driver_installation": "COMPONENTS_PRESENT_VERSION_PORTS_UNVERIFIED",
          "execution_enabled": config["execution"]["enabled"],
          "network_connections": 0, "robot_commands_sent": 0,
          "note": "Package metadata only; Docker daemon, RAPID communication and physical cell are not tested."})
    return 0 if all(v != "NOT_INSTALLED" for v in versions.values()) else 2


def close_ros(ros, timeout):
    try:
        ros.close(timeout=timeout)
    finally:
        ros.terminate()


def bridge_check(require_driver=False):
    config = load_config()
    c = validate_connection(config, require_target=require_driver)
    if require_driver:
        check_env(config)
    import roslibpy
    roslibpy.set_rosapi_timeout(c["timeout_s"])
    ros = roslibpy.Ros(host=c["rosbridge_host"], port=c["rosbridge_port"])
    try:
        ros.run(timeout=c["timeout_s"])
        if not ros.is_connected:
            raise RuntimeError("Local rosbridge did not connect")
        result = {"mode": "ROS_METADATA_ONLY", "bridge_connected": True, "robot_commands_sent": 0}
        if require_driver:
            result["driver"] = driver_metadata(ros, config, roslibpy)
        else:
            result["topics"] = ros.get_topics()
        emit(result)
        return 0 if not require_driver or result["driver"]["settings_match"] else 2
    finally:
        close_ros(ros, c["timeout_s"])


def send_text(config):
    c = validate_connection(config)
    check_env(config)
    if importlib.metadata.version("compas_rrc") != "2.0.0":
        raise RuntimeError("This helper is reviewed for compas_rrc==2.0.0")
    import roslibpy
    import compas_rrc as rrc
    roslibpy.set_rosapi_timeout(c["timeout_s"])
    ros = rrc.RosClient(host=c["rosbridge_host"], port=c["rosbridge_port"])
    try:
        ros.run(timeout=c["timeout_s"])
        if not ros.is_connected:
            raise RuntimeError("Local rosbridge did not connect")
        require_driver(ros, config, roslibpy)
        abb = rrc.AbbClient(ros, c["robot_namespace"])
        feedback = abb.send_and_wait(rrc.PrintText(TEXT), timeout=c["timeout_s"])
        if isinstance(feedback, Exception):
            raise feedback
        emit({"mode": "PRINT_TEXT_SENT", "text": TEXT, "feedback": str(feedback),
              "note": "Check this text on the intended controller pendant. No motion command was sent."})
        return 0
    finally:
        close_ros(ros, c["timeout_s"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action")
    commands.add_parser("check", help="Local metadata only; default")
    config = commands.add_parser("configure", help="Save confirmed target to JSON and .env; disables motion execution")
    config.add_argument("--robot-ip", required=True)
    config.add_argument("--streaming-port", type=int, default=30101)
    config.add_argument("--state-port", type=int, default=30201)
    config.add_argument("--namespace", default="rob1")
    config.add_argument("--bridge-port", type=int, default=9090)
    commands.add_parser("export-env", help="Regenerate .env from config_abb.json; no network")
    bridge = commands.add_parser("bridge", help="Read ROS metadata; no robot instructions")
    bridge.add_argument("--driver", action="store_true")
    hello = commands.add_parser("hello", help="Preview PrintText; --send transmits once")
    hello.add_argument("--send", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action in (None, "check"):
            return local_check()
        if args.action == "configure":
            configure(args)
            return 0
        if args.action == "export-env":
            export_env()
            return 0
        if args.action == "bridge":
            return bridge_check(args.driver)
        if not args.send:
            emit({"mode": "PREVIEW_ONLY", "instruction": "PrintText", "text": TEXT,
                  "network_connections": 0, "robot_commands_sent": 0})
            return 0
        return send_text(load_config())
    except Exception as error:
        print("FAILED: {}".format(error), file=sys.stderr)
        if args.action == "hello" and args.send:
            print("No automatic retry. Timeout/disconnect does not cancel accepted instructions.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
