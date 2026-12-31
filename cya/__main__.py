import sys

from cya.windows_sender import register, unregister

def main(arguments):
    if arguments not in (["install"], ["uninstall"]):
        print("usage: python -m cya install | uninstall")
        return 1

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

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
