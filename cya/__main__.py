import sys

from cya.core import delete_logs, list_logs, log_folder
from cya.windows_sender import register, unregister

def clear():
    found = len(list_logs(log_folder()))
    deleted = delete_logs(log_folder())
    print(f"deleted {deleted} of {found} logs.")
    if deleted < found:
        return 1
    return 0

def main(arguments):
    if arguments not in (["install"], ["uninstall"], ["clear"]):
        print("usage: python -m cya install | uninstall | clear")
        return 1

    if arguments == ["clear"]:
        return clear()

    if sys.platform != "win32":
        print("nothing to do: c.y.a only shows notifications on Windows.")
        return 0

    if arguments == ["install"]:
        register()
        print("notifications will come from C.Y.A.")
        print("if you ran this inside the Claude desktop app, run it again from a normal terminal.")
    else:
        unregister()
        print("C.Y.A is no longer registered as a notification sender.")

    return 0

def run():
    return main(sys.argv[1:])

if __name__ == "__main__":
    sys.exit(run())
