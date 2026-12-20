#!/usr/bin/env python3
import json
import os
import re
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import urllib.request

UPDATE_FEED_URL = "https://raw.githubusercontent.com/bibitato922-wq/latitude-OS/main/updates.json"
RELEASE_FILE = "/etc/latitude-release"

FALLBACK_UPDATES = [
    {
        "version": "2.1.0",
        "codename": "Glacier",
        "notes": "• Added GIMP image editor and Audacity audio editor\n• Latest Debian security patches",
        "packages": ["gimp", "audacity"]
    },
    {
        "version": "2.2.0",
        "codename": "Polaris",
        "notes": "• Added LibreOffice productivity suite\n• System stability and firmware updates",
        "packages": ["libreoffice"]
    }
]


def get_release_info():
    ver, code = "2.0.0", "Apex"
    if os.path.exists(RELEASE_FILE):
        with open(RELEASE_FILE, "r") as f:
            for line in f:
                if line.startswith("VERSION="):
                    ver = line.strip().split("=", 1)[1]
                elif line.startswith("CODENAME="):
                    code = line.strip().split("=", 1)[1]
    return ver, code


def version_tuple(v):
    return tuple(map(int, v.split(".")))


def sanitize_packages(pkgs):
    return [p for p in pkgs if re.fullmatch(r"[a-z0-9][a-z0-9.+\-]+", p)]


class LatitudeUpdater(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Latitude OS Updater")
        self.geometry("500x400")
        self.configure(bg="#0b1120")
        self.resizable(False, False)

        self.current_ver, self.current_code = get_release_info()
        self.pending_update = None

        self.build_ui()
        self.check_updates()

    def build_ui(self):
        header = tk.Frame(self, bg="#0f172a", pady=14, padx=18)
        header.pack(fill="x")
        tk.Label(header, text="LATITUDE OS UPDATER", font=("Sans", 15, "bold"),
                 bg="#0f172a", fg="#f8fafc").pack(anchor="w")
        self.ver_label = tk.Label(header, text=f"Installed: v{self.current_ver} ({self.current_code})",
                                  font=("Sans", 9), bg="#0f172a", fg="#94a3b8")
        self.ver_label.pack(anchor="w")

        body = tk.Frame(self, bg="#0b1120", padx=18, pady=14)
        body.pack(fill="both", expand=True)

        self.status_label = tk.Label(body, text="Checking for updates...", font=("Sans", 11, "bold"),
                                     bg="#0b1120", fg="#38bdf8")
        self.status_label.pack(anchor="w", pady=(0, 8))

        self.notes_box = tk.Text(body, height=8, bg="#0f172a", fg="#e2e8f0",
                                 relief="flat", font=("Sans", 10), padx=12, pady=10)
        self.notes_box.pack(fill="x", pady=(0, 12))
        self.notes_box.config(state="disabled")

        self.progress = ttk.Progressbar(body, mode="indeterminate", length=460)
        self.progress.pack(fill="x", pady=(0, 14))

        btn_frame = tk.Frame(body, bg="#0b1120")
        btn_frame.pack(fill="x")

        self.install_btn = tk.Button(btn_frame, text="Install OS Rollout", command=self.start_install,
                                     bg="#2563eb", fg="white", font=("Sans", 9, "bold"),
                                     relief="flat", padx=14, pady=7, state="disabled")
        self.install_btn.pack(side="left", padx=(0, 8))

        self.sec_btn = tk.Button(btn_frame, text="Install Security Patches", command=self.start_security_upgrade,
                                 bg="#16a34a", fg="white", font=("Sans", 9, "bold"),
                                 relief="flat", padx=14, pady=7)
        self.sec_btn.pack(side="left", padx=4)

        tk.Button(btn_frame, text="Check Again", command=self.check_updates,
                  bg="#334155", fg="white", font=("Sans", 9),
                  relief="flat", padx=12, pady=7).pack(side="right")

    def set_notes(self, text):
        self.notes_box.config(state="normal")
        self.notes_box.delete("1.0", tk.END)
        self.notes_box.insert(tk.END, text)
        self.notes_box.config(state="disabled")

    def fetch_feed(self):
        try:
            with urllib.request.urlopen(UPDATE_FEED_URL, timeout=5) as resp:
                return json.loads(resp.read().decode())
        except Exception:
            return FALLBACK_UPDATES

    def check_updates(self):
        self.current_ver, self.current_code = get_release_info()
        self.ver_label.config(text=f"Installed: v{self.current_ver} ({self.current_code})")
        updates = self.fetch_feed()

        newer = [u for u in updates if version_tuple(u["version"]) > version_tuple(self.current_ver)]
        newer.sort(key=lambda u: version_tuple(u["version"]))

        if newer:
            self.pending_update = newer[0]
            v = self.pending_update["version"]
            c = self.pending_update["codename"]
            self.status_label.config(text=f"Update Available: v{v} ({c})", fg="#4ade80")
            self.set_notes(self.pending_update["notes"])
            self.install_btn.config(state="normal")
        else:
            self.pending_update = None
            self.status_label.config(text="Latitude OS is up to date!", fg="#94a3b8")
            self.set_notes("You are running the latest Latitude OS release.\nYou can still click 'Install Security Patches' to pull Debian security updates.")
            self.install_btn.config(state="disabled")

    def start_install(self):
        if not self.pending_update:
            return
        self.toggle_busy(True, "Installing Latitude OS rollout...")
        threading.Thread(target=self.run_install, daemon=True).start()

    def start_security_upgrade(self):
        self.toggle_busy(True, "Applying Debian security patches...")
        threading.Thread(target=self.run_security_upgrade, daemon=True).start()

    def toggle_busy(self, busy, msg=""):
        state = "disabled" if busy else "normal"
        self.install_btn.config(state=state)
        self.sec_btn.config(state=state)
        if busy:
            self.status_label.config(text=msg, fg="#facc15")
            self.progress.start(12)
        else:
            self.progress.stop()

    def run_install(self):
        update = self.pending_update
        pkgs = sanitize_packages(update.get("packages", []))
        ver = re.sub(r"[^0-9.]", "", update["version"])
        code = re.sub(r"[^A-Za-z0-9_-]", "", update["codename"])
        try:
            install_part = f"apt-get install -y {' '.join(pkgs)} && " if pkgs else ""
            cmd = [
                "pkexec", "bash", "-c",
                f"apt-get update && {install_part}"
                f"printf 'VERSION={ver}\\nCODENAME={code}\\n' > {RELEASE_FILE}"
            ]
            subprocess.run(cmd, check=True)
            self.after(0, self.finish_task, True, f"Latitude OS updated to v{ver} ({code})!")
        except Exception as e:
            self.after(0, self.finish_task, False, str(e))

    def run_security_upgrade(self):
        try:
            cmd = ["pkexec", "bash", "-c", "apt-get update && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y"]
            subprocess.run(cmd, check=True)
            self.after(0, self.finish_task, True, "All system security patches have been installed.")
        except Exception as e:
            self.after(0, self.finish_task, False, str(e))

    def finish_task(self, success, msg):
        self.toggle_busy(False)
        if success:
            messagebox.showinfo("Update Complete", msg)
            self.check_updates()
        else:
            self.status_label.config(text="Update failed", fg="#f87171")
            messagebox.showerror("Update Error", f"Could not complete update:\n{msg}")
            self.check_updates()


if __name__ == "__main__":
    app = LatitudeUpdater()
    app.mainloop()
