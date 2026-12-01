"""Shared PC configuration and ROS destination checks. No network on import."""
import ipaddress
import math
import re


def validate_connection(config, require_target=True):
    values = dict(config["connection"])
    # This Compose bundle exposes rosbridge on this PC only.
    if values["rosbridge_host"] != "127.0.0.1":
        raise ValueError("This JW Docker bundle uses rosbridge_host 127.0.0.1 on this PC.")
    for key in ("rosbridge_port", "robot_streaming_port", "robot_state_port"):
        value = values[key]
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 65535:
            raise ValueError("Invalid port: " + key)
    if values["robot_streaming_port"] == values["robot_state_port"]:
        raise ValueError("Streaming and state ports must differ")
    namespace = values["robot_namespace"]
    if not isinstance(namespace, str) or not re.fullmatch(r"/?[A-Za-z][A-Za-z0-9_]*", namespace):
        raise ValueError("Use a single ROS namespace, for example /rob1")
    values["robot_namespace"] = "/" + namespace.lstrip("/")
    timeout = values["timeout_s"]
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout_s must be a finite positive number")
    if require_target:
        target = values["controller_ip"]
        # Official starter route from Docker Desktop to RobotStudio on THIS PC.
        # Only this exact hostname is allowed; physical controllers still use a verified IPv4.
        if target != "host.docker.internal":
            address = ipaddress.IPv4Address(target)
            if address.is_loopback or address.is_unspecified or address.is_multicast or address.is_reserved:
                raise ValueError("Use the confirmed controller IPv4, or host.docker.internal for a local virtual controller.")
            values["controller_ip"] = str(address)
    return values


def env_values(config):
    c = validate_connection(config)
    return {"ROBOT_IP": c["controller_ip"],
            "ROBOT_STREAMING_PORT": str(c["robot_streaming_port"]),
            "ROBOT_STATE_PORT": str(c["robot_state_port"]),
            "ROBOT_NAMESPACE": c["robot_namespace"].lstrip("/"),
            "ROSBRIDGE_PORT": str(c["rosbridge_port"])}


def render_env(config):
    values = env_values(config)
    return ("# Generated from config_abb.json by gofa.py. Do not edit separately.\n"
            + "\n".join(key + "=" + values[key] for key in sorted(values)) + "\n")


def driver_metadata(ros, config, roslibpy):
    c = validate_connection(config)
    ns = c["robot_namespace"]
    expected = {"robot_ip_address": c["controller_ip"],
                "robot_streaming_port": c["robot_streaming_port"],
                "robot_state_port": c["robot_state_port"], "protocol_version": 2}
    actual = {key: roslibpy.Param(ros, ns + "/" + key).get(timeout=c["timeout_s"])
              for key in expected}
    topics = ros.get_topics()
    required = [ns + "/robot_command", ns + "/robot_response"]
    return {"expected": expected, "actual": actual,
            "topics_present": {topic: topic in topics for topic in required},
            "settings_match": actual == expected and all(topic in topics for topic in required),
            "note": "ROS metadata alone does not prove RAPID communication or robot readiness."}


def require_driver(ros, config, roslibpy):
    result = driver_metadata(ros, config, roslibpy)
    if not result["settings_match"]:
        raise RuntimeError("Driver destination/ports/protocol/topics mismatch; no robot command sent. " + str(result))
    return result
