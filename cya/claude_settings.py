import json
import os
import shlex
import shutil
import subprocess
import sys

from cya.claude_code import COMMAND_TOOLS, EDIT_TOOLS

HOOK_MODULE = "-m cya.claude_code"
RECORDED_TOOLS = "|".join(("Read",) + EDIT_TOOLS + COMMAND_TOOLS)

def settings_path():
    folder = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    return os.path.join(folder, "settings.json")

def in_desktop_app():
    return os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "claude-desktop"

def hook_command():
    python = sys.executable.replace("\\", "/")
    return f"{shlex.quote(python)} -E -P {HOOK_MODULE}"

def is_installed():
    command = [sys.executable, "-E", "-P", "-c", "import cya.claude_code"]
    return subprocess.run(command, capture_output=True).returncode == 0

def is_understood(settings):
    if not isinstance(settings, dict) or not isinstance(settings.get("hooks", {}), dict):
        return False

    for groups in settings.get("hooks", {}).values():
        if not isinstance(groups, list):
            return False
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("hooks", []), list):
                return False

    return True

def load_settings():
    if not os.path.exists(settings_path()):
        return {}

    with open(settings_path(), encoding="utf-8-sig") as file:
        settings = json.load(file)
    if not is_understood(settings):
        raise ValueError("the settings do not have the expected shape")

    return settings

def is_cya_hook(hook):
    return isinstance(hook, dict) and HOOK_MODULE in str(hook.get("command"))

def without_cya_hooks(settings):
    events = {}
    for event, groups in settings.get("hooks", {}).items():
        kept_groups = []
        for group in groups:
            hooks = group.get("hooks", [])
            kept = [hook for hook in hooks if not is_cya_hook(hook)]
            if kept or not hooks:
                kept_groups.append({**group, "hooks": kept} if hooks else group)
        if kept_groups or not groups:
            events[event] = kept_groups

    cleaned = {**settings}
    if events:
        cleaned["hooks"] = events
    elif settings.get("hooks"):
        del cleaned["hooks"]
    return cleaned

def with_cya_hooks(settings):
    connected = without_cya_hooks(settings)
    hook = {"type": "command", "command": hook_command()}

    events = {**connected.get("hooks", {})}
    for event in ("PostToolUse", "PostToolUseFailure"):
        events[event] = events.get(event, []) + [{"matcher": RECORDED_TOOLS, "hooks": [hook]}]
    events["Stop"] = events.get("Stop", []) + [{"hooks": [hook]}]

    connected["hooks"] = events
    return connected

def list_cya_hooks(settings):
    found = []
    for event, groups in settings.get("hooks", {}).items():
        for group in groups:
            for hook in group.get("hooks", []):
                if is_cya_hook(hook):
                    found.append((event, group.get("matcher"), hook["command"]))

    return sorted(found, key=str)

def is_connected(settings):
    return list_cya_hooks(settings) == list_cya_hooks(with_cya_hooks(settings))

def save_settings(settings):
    path = os.path.realpath(settings_path())
    new_path = path + ".new-cya"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        with open(new_path, "w", encoding="utf-8") as file:
            json.dump(settings, file, indent=2, ensure_ascii=False)
            file.write("\n")
        if os.path.exists(path):
            shutil.copymode(path, new_path)
        os.replace(new_path, path)
    finally:
        if os.path.exists(new_path):
            os.remove(new_path)

def connect():
    settings = load_settings()
    if is_connected(settings):
        return

    path = settings_path()
    if os.path.exists(path) and not list_cya_hooks(settings):
        shutil.copyfile(path, path + ".before-cya")
    save_settings(with_cya_hooks(settings))

def disconnect():
    settings = load_settings()
    cleaned = without_cya_hooks(settings)
    if cleaned != settings:
        save_settings(cleaned)

def connection_status():
    settings = load_settings()
    if not list_cya_hooks(settings):
        return "not connected"
    if not is_connected(settings):
        return "out of date. run `python -m cya install` again."
    return "connected"
