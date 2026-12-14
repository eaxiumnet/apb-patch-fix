#!/usr/bin/env python3
"""
APB Patch Fix - ONE COMMAND installer + launcher.

Usage:
    py fix.py          (or:  python fix.py)

What it does, step by step (you can watch it happen):
    1. Asks Windows for administrator rights (hosts file needs them).
    2. Adds ONE line to your hosts file:
           127.0.0.1  apb-patch-gamersfirst.b-cdn.net  # APB_PATCH_MIRROR
       This points the launcher's patch requests at this PC instead of
       the broken CDN edge.
    3. Starts apb_proxy.py (the tiny local mirror) in a visible window.
    4. Launches the APB launcher so it can patch and let you PLAY.
    5. Waits here until you press Enter in THIS window, then cleans up:
       removes the hosts line and stops the proxy. Back to normal.

To remove everything without running this again, use CLEANUP.bat.

Requires: Python 3 -> https://www.python.org/downloads/
          (tick "Add python.exe to PATH" during install)
"""
import ctypes
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HOSTS = r"C:\Windows\System32\drivers\etc\hosts"
MARKER = "APB_PATCH_MIRROR"
HOST_LINE = f"127.0.0.1 apb-patch-gamersfirst.b-cdn.net # {MARKER}"
LAUNCHER = r"C:\Program Files (x86)\Steam\steamapps\common\APB Reloaded\Launcher\APBLauncher.exe"


def is_admin():
    return ctypes.windll.shell32.IsUserAnAdmin() != 0


def relaunch_elevated():
    """Re-run this script with administrator rights (shows Windows prompt)."""
    params = " ".join(f'"{a}"' for a in sys.argv)
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, HERE, 1)


def add_hosts_line():
    with open(HOSTS, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()
    if MARKER in content:
        print("Hosts entry already present.")
        return
    with open(HOSTS, "a", encoding="utf-8") as f:
        f.write("\n" + HOST_LINE + "\n")
    print("Hosts entry added.")


def remove_hosts_line():
    with open(HOSTS, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()
    kept = [ln for ln in lines if MARKER not in ln]
    with open(HOSTS, "w", encoding="utf-8") as f:
        f.writelines(kept)
    print("Hosts entry removed.")


def flush_dns():
    subprocess.run(["ipconfig", "/flushdns"], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)


def start_proxy():
    """Start apb_proxy.py in its own window so its log stays visible."""
    proxy = os.path.join(HERE, "apb_proxy.py")
    return subprocess.Popen(
        [sys.executable, proxy],
        cwd=HERE,
        creationflags=subprocess.CREATE_NEW_CONSOLE,
    )


def stop_proxy(proc):
    if proc is None:
        return
    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def launch_apb():
    if os.path.exists(LAUNCHER):
        subprocess.Popen([LAUNCHER], cwd=os.path.dirname(LAUNCHER))
        print("APB launcher started - it will patch, then PLAY.")
    else:
        print("APB launcher not found at the usual Steam path.")
        print("Start APB from Steam now (the fix window must stay open).")


def main():
    print("=" * 52)
    print(" APB Patch Fix")
    print("=" * 52)

    if not is_admin():
        print("Asking Windows for administrator rights...")
        relaunch_elevated()
        return

    add_hosts_line()
    flush_dns()

    proxy = start_proxy()
    print("Local mirror started in its own window (keep it open).")
    time.sleep(2)  # give the proxy a moment to bind port 80

    launch_apb()

    print()
    print(">>> When PLAY works in the launcher, come back here and press Enter.")
    print(">>> This window then removes the fix cleanly. (Ctrl+C also works.)")
    try:
        input("\nPress ENTER to finish and clean up... ")
    except KeyboardInterrupt:
        print("\nInterrupted - cleaning up...")

    stop_proxy(proxy)
    remove_hosts_line()
    flush_dns()
    print()
    print("Done. APB is back to using the normal servers.")
    print("Run fix.py again any time the CDN breaks again.")


if __name__ == "__main__":
    main()
