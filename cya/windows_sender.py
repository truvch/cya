import sys

if sys.platform == "win32":
    import winreg

SENDER_ID = "CYA.CheckYourAgent"
SENDER_KEY = rf"Software\Classes\AppUserModelId\{SENDER_ID}"

def register():
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, SENDER_KEY) as key:
        winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, "C.Y.A")

def unregister():
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, SENDER_KEY)
    except FileNotFoundError:
        return

def is_registered():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, SENDER_KEY):
            return True
    except FileNotFoundError:
        return False
