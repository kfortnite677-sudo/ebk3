import os
import sys
import subprocess

import webview

CNW = 0x08000000  # CREATE_NO_WINDOW


def resource(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def run(cmd, timeout=60):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, creationflags=CNW)


def fmt(n):
    gb = n / 1e9
    if gb >= 1:
        return "%.1f GB" % gb
    return "%.0f MB" % (n / 1e6)


class Api:
    def flush_dns(self):
        try:
            r = run(["ipconfig", "/flushdns"])
            return {"ok": r.returncode == 0, "msg": "DNS cache flushed" if r.returncode == 0 else "Couldn't flush DNS"}
        except Exception as e:
            return {"ok": False, "msg": str(e)}

    def clean_temp(self):
        dirs = [os.environ.get("TEMP"), os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "Temp")]
        freed = 0
        for d in dirs:
            if not d or not os.path.isdir(d):
                continue
            for root, subdirs, files in os.walk(d, topdown=False):
                for f in files:
                    p = os.path.join(root, f)
                    try:
                        size = os.path.getsize(p)
                        os.remove(p)
                        freed += size
                    except Exception:
                        pass  # in use or protected, skip
                for s in subdirs:
                    try:
                        os.rmdir(os.path.join(root, s))  # only removes empty folders
                    except Exception:
                        pass
        return {"ok": True, "msg": "Freed " + fmt(freed) + " of temp files"}

    def restore_point(self):
        ps = ("$ErrorActionPreference='Stop';$w=$null;"
              "Checkpoint-Computer -Description 'EBK restore point' -RestorePointType MODIFY_SETTINGS "
              "-WarningVariable w -WarningAction SilentlyContinue;"
              "if($w){exit 2}")
        try:
            r = run(["powershell", "-NoProfile", "-Command", ps], timeout=180)
            if r.returncode == 0:
                return {"ok": True, "msg": "Restore point created"}
            if r.returncode == 2:
                return {"ok": False, "msg": "Windows allows one restore point per 24 hours, and one was made recently"}
            return {"ok": False, "msg": "Couldn't create one. Check that System Protection is on for your drive"}
        except Exception as e:
            return {"ok": False, "msg": str(e)}


def main():
    webview.create_window(
        "EBK Tweaking Software",
        resource("index.html"),
        js_api=Api(),
        width=1240,
        height=800,
        min_size=(900, 620),
        background_color="#050506",
    )
    webview.start()


if __name__ == "__main__":
    main()
