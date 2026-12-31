import sys

from cya.claude_settings import connect, connection_status, disconnect, in_desktop_app, is_installed, settings_path
from cya.core import delete_logs, list_logs, log_folder
from cya.windows_sender import is_registered, register, unregister

def clear():
    found = len(list_logs(log_folder()))
    deleted = delete_logs(log_folder())
    print(f"deleted {deleted} of {found} logs.")
    if deleted < found:
        return 1
    return 0

def install_sender():
    if sys.platform != "win32":
        return
    if in_desktop_app() and not is_registered():
        print("notifications will come from PowerShell. run `python -m cya install` from a normal terminal to change that.")
        return

    if not in_desktop_app():
        register()
    print("notifications will come from C.Y.A.")

def install():
    if not is_installed():
        print("nothing was changed: install c.y.a first, with `pip install git+https://github.com/truvch/cya`.")
        return 1

    try:
        connect()
    except (OSError, ValueError) as error:
        print(f"nothing was changed: {settings_path()} could not be used ({error}).")
        return 1

    print("c.y.a is connected to Claude Code. it starts working in new sessions.")
    install_sender()
    return 0

def uninstall_sender():
    if sys.platform != "win32":
        return
    if in_desktop_app():
        print("run `python -m cya uninstall` from a normal terminal too, to remove the C.Y.A notification sender.")
        return

    unregister()

def uninstall():
    try:
        disconnect()
    except (OSError, ValueError) as error:
        print(f"nothing was changed: {settings_path()} could not be used ({error}).")
        return 1

    print("c.y.a is no longer connected to Claude Code.")
    uninstall_sender()
    print("your logs are still there. `python -m cya clear` deletes them.")
    return 0

def sender_status():
    if sys.platform != "win32":
        return "only on Windows"
    if is_registered():
        return "from C.Y.A"
    return "from PowerShell"

def status():
    exit_code = 0
    try:
        hooks = connection_status()
    except (OSError, ValueError) as error:
        hooks = f"unknown, {settings_path()} could not be used ({error})."
        exit_code = 1

    print(f"hooks: {hooks}")
    print(f"notifications: {sender_status()}")
    print(f"logs: {len(list_logs(log_folder()))}")
    return exit_code

def main(arguments):
    if arguments not in (["install"], ["status"], ["uninstall"], ["clear"]):
        print("usage: python -m cya install | status | uninstall | clear")
        return 1

    if arguments == ["clear"]:
        return clear()
    if arguments == ["install"]:
        return install()
    if arguments == ["status"]:
        return status()

    return uninstall()

def run():
    return main(sys.argv[1:])

if __name__ == "__main__":
    sys.exit(run())
