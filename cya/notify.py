import ntpath
import os
import subprocess
import sys

from cya.windows_sender import SENDER_ID, is_registered

FINDING_LABELS = ("Problem:", "Worth checking:")

NO_WINDOW = 0x08000000

POWERSHELL_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"

SHOW_NOTIFICATION = r"""
$null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime]
$xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent('ToastText02')
$lines = $xml.GetElementsByTagName('text')
$null = $lines.Item(0).AppendChild($xml.CreateTextNode('Check Your Agent'))
$null = $lines.Item(1).AppendChild($xml.CreateTextNode($env:CYA_TEXT))
$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($env:CYA_SENDER).Show($toast)
"""

def notification_text(report):
    findings = []
    for line in report.splitlines():
        if line.startswith(FINDING_LABELS):
            findings.append(line)

    if not findings:
        return ""
    if len(findings) == 1:
        return findings[0]

    return f"{findings[0]} (and {len(findings) - 1} more)"

def powershell_path():
    windows = os.environ.get("SystemRoot", "C:\\Windows")
    return ntpath.join(windows, "System32", "WindowsPowerShell", "v1.0", "powershell.exe")

def notify(report):
    text = notification_text(report)
    if not text or sys.platform != "win32":
        return

    sender = SENDER_ID if is_registered() else POWERSHELL_ID

    try:
        subprocess.Popen(
            [powershell_path(), "-NoProfile", "-NonInteractive", "-Command", SHOW_NOTIFICATION],
            env={**os.environ, "CYA_TEXT": text, "CYA_SENDER": sender},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=NO_WINDOW,
        )
    except OSError:
        return
