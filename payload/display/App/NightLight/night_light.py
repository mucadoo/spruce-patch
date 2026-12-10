#!/usr/bin/env python3
"""Night light for spruce display calibration (hue + saturation).

Modes: off, on, auto (on between start_hour and end_hour, wrapping midnight).
Applies through flip-system.json / TrimUI color_temperature when present, and
modetest on Rockchip (Miyoo Flip).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

CONFIG = Path("/mnt/SDCARD/Saves/spruce/night-light.json")
SYSTEM_CANDIDATES = [
    Path("/mnt/SDCARD/Saves/flip-system.json"),
    Path("/mnt/SDCARD/Saves/trimui-brick-system.json"),
    Path("/mnt/SDCARD/Saves/trimui-smart-pro-system.json"),
    Path("/mnt/SDCARD/Saves/trimui-smart-pro-s-system.json"),
]

DEFAULTS = {
    "mode": "auto",
    "start_hour": 19,
    "end_hour": 7,
    "day_hue": 10,
    "day_saturation": 14,
    "day_brightness": 7,
    # On Flip, lower hue reads warmer than the stock 10; higher looks cooler.
    "night_hue": 4,
    "night_saturation": 8,
    "night_brightness": 5,
    "active": False,
}


def clamp(value, lo, hi):
    return max(lo, min(hi, int(value)))


def load_config():
    data = dict(DEFAULTS)
    if CONFIG.is_file():
        try:
            loaded = json.loads(CONFIG.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data.update(loaded)
        except (OSError, ValueError, TypeError):
            pass
    data["mode"] = str(data.get("mode", "auto")).lower()
    if data["mode"] not in ("off", "on", "auto"):
        data["mode"] = "auto"
    data["start_hour"] = clamp(data.get("start_hour", 19), 0, 23)
    data["end_hour"] = clamp(data.get("end_hour", 7), 0, 23)
    data["day_hue"] = clamp(data.get("day_hue", 10), 0, 20)
    data["day_saturation"] = clamp(data.get("day_saturation", 14), 0, 20)
    data["day_brightness"] = clamp(data.get("day_brightness", 7), 0, 20)
    data["night_hue"] = clamp(data.get("night_hue", 4), 0, 20)
    data["night_saturation"] = clamp(data.get("night_saturation", 8), 0, 20)
    data["night_brightness"] = clamp(data.get("night_brightness", 5), 0, 20)
    data["active"] = bool(data.get("active", False))
    return data


def save_config(data):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def find_system_json():
    for path in SYSTEM_CANDIDATES:
        if path.is_file():
            return path
    saves = Path("/mnt/SDCARD/Saves")
    if saves.is_dir():
        matches = sorted(saves.glob("*-system.json"))
        if matches:
            return matches[0]
    return None


def read_system(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, ValueError, TypeError):
        pass
    return {}


def write_system(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def current_levels(system):
    hue = clamp(system.get("hue", DEFAULTS["day_hue"]), 0, 20)
    sat = clamp(system.get("saturation", DEFAULTS["day_saturation"]), 0, 20)
    bright = clamp(system.get("brightness", DEFAULTS["day_brightness"]), 0, 20)
    return hue, sat, bright


def apply_hardware(hue, saturation, brightness):
    hue = clamp(hue, 0, 20)
    saturation = clamp(saturation, 0, 20)
    brightness = clamp(brightness, 0, 20)
    # Miyoo Flip / Rockchip DRM plane.
    try:
        subprocess.run(
            ["modetest", "-M", "rockchip", "-a", "-w", f"179:hue:{hue * 5}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        subprocess.run(
            ["modetest", "-M", "rockchip", "-a", "-w", f"179:saturation:{saturation * 5}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        subprocess.run(
            ["modetest", "-M", "rockchip", "-a", "-w", f"179:brightness:{brightness * 5}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        pass
    # TrimUI color temperature uses the same config "hue" scale.
    temp_path = Path("/sys/devices/virtual/disp/disp/attr/color_temperature")
    sat_path = Path("/sys/devices/virtual/disp/disp/attr/enhance_saturation")
    bright_path = Path("/sys/devices/virtual/disp/disp/attr/enhance_bright")
    try:
        if temp_path.is_file():
            temp_path.write_text(str((hue * 5) - 50), encoding="utf-8")
        if sat_path.is_file():
            sat_path.write_text(str(saturation * 5), encoding="utf-8")
        if bright_path.is_file():
            bright_path.write_text(str(brightness * 5), encoding="utf-8")
    except OSError:
        pass


def apply_levels(hue, saturation, brightness):
    path = find_system_json()
    if path is not None:
        system = read_system(path)
        system["hue"] = clamp(hue, 0, 20)
        system["saturation"] = clamp(saturation, 0, 20)
        system["brightness"] = clamp(brightness, 0, 20)
        write_system(path, system)
    apply_hardware(hue, saturation, brightness)


def hour_now():
    return time.localtime().tm_hour


def should_be_night(cfg, hour=None):
    mode = cfg["mode"]
    if mode == "off":
        return False
    if mode == "on":
        return True
    if hour is None:
        hour = hour_now()
    start = cfg["start_hour"]
    end = cfg["end_hour"]
    if start == end:
        return True
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


def sync(cfg=None):
    """Apply day or night profile. Re-applies when the desired state changes."""
    cfg = load_config() if cfg is None else cfg
    want_night = should_be_night(cfg)
    path = find_system_json()
    system = read_system(path) if path is not None else {}
    if system:
        hue, sat, bright = current_levels(system)
    else:
        hue, sat, bright = cfg["day_hue"], cfg["day_saturation"], cfg["day_brightness"]

    if want_night and not cfg["active"]:
        cfg["day_hue"] = hue
        cfg["day_saturation"] = sat
        cfg["day_brightness"] = bright
        apply_levels(cfg["night_hue"], cfg["night_saturation"], cfg["night_brightness"])
        cfg["active"] = True
        save_config(cfg)
        return "night"
    if (not want_night) and cfg["active"]:
        cfg["night_hue"] = hue
        cfg["night_saturation"] = sat
        cfg["night_brightness"] = bright
        apply_levels(cfg["day_hue"], cfg["day_saturation"], cfg["day_brightness"])
        cfg["active"] = False
        save_config(cfg)
        return "day"
    return "night" if cfg["active"] else "day"


def set_mode(mode):
    cfg = load_config()
    mode = str(mode).lower()
    if mode not in ("off", "on", "auto"):
        mode = "auto"
    cfg["mode"] = mode
    save_config(cfg)
    return sync(cfg)


def cycle_mode():
    cfg = load_config()
    order = ["off", "on", "auto"]
    try:
        nxt = order[(order.index(cfg["mode"]) + 1) % len(order)]
    except ValueError:
        nxt = "auto"
    return set_mode(nxt)


def adjust_hour(which, delta):
    cfg = load_config()
    key = "start_hour" if which == "start" else "end_hour"
    cfg[key] = (clamp(cfg[key], 0, 23) + int(delta)) % 24
    save_config(cfg)
    sync(cfg)
    return cfg[key]


def format_hour(hour):
    return f"{int(hour):02d}:00"


def status_line():
    mode = load_config()["mode"]
    if mode == "auto":
        return "Auto"
    if mode == "on":
        return "On"
    return "Off"


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print("usage: night_light.py status|sync|cycle|set <off|on|auto>|start <+|-|N>|end <+|-|N>")
        return 1
    cmd = argv[1]
    if cmd == "status":
        print(status_line())
        return 0
    if cmd == "mode":
        print(load_config()["mode"])
        return 0
    if cmd == "active":
        print("1" if load_config()["active"] else "0")
        return 0
    if cmd == "sync":
        print(sync())
        return 0
    if cmd == "cycle":
        cycle_mode()
        print(status_line())
        return 0
    if cmd == "set" and len(argv) >= 3:
        set_mode(argv[2])
        print(status_line())
        return 0
    if cmd in ("start", "end") and len(argv) >= 3:
        token = argv[2]
        if token in ("+", "up", "right"):
            delta = 1
        elif token in ("-", "down", "left"):
            delta = -1
        else:
            delta = int(token)
        hour = adjust_hour(cmd, delta)
        print(format_hour(hour))
        return 0
    if cmd == "start_hour":
        print(format_hour(load_config()["start_hour"]))
        return 0
    if cmd == "end_hour":
        print(format_hour(load_config()["end_hour"]))
        return 0
    print("unknown command", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
