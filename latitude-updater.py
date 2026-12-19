#!/usr/bin/env python3
import json
import os
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import urllib.request

# Point this to a hosted updates.json (e.g., GitHub Pages or raw GitHub URL)
UPDATE_FEED_URL = "https://raw.githubusercontent.com/YOUR_USERNAME/latitude-os/main/updates.json"
RELEASE_FILE = "/etc/latitude-release"

# Fallback feed so you can test rollouts immediately even offline
FALLBACK_UPDATES = [
    {
        "version": "1.1.0",
        "codename": "Aurora",
        "notes": "• Added system monitor (htop) and terminal tools\n• Improved desktop responsiveness\n• Security patches",
        "packages": ["htop", "neofetch"]
    },
    {
        "version": "1.2.0",
        "codename": "Stratos",
        "notes": "• Added media player (VLC) and code editor (Geany)\n• Updated system libraries",
        "packages": ["vlc", "geany"]
    }
]


def get_current_version():
    if os.path.exists(RELEASE_FILE):
        with open(RELEASE_FILE, "r") as f:
            for line in f:
                if line.startswith("VERSION="):
                    return line.strip().split("=")[1]
    return "1.0.0"


def version_tuple(v):
    return tuple(map(int, v.split(".")))


class LatitudeUpdater(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Latitude OS Updater")
        self.geometry("460x360")
        self.configure(bg="#121826")
        self.resizable(False, False)

        self.current_ver = get_current_version()
        self.pending_update = None

        self.build_ui()
        self.check_updates()

    def build_ui(self):
        tk.Label(
            self, text="Latitude OS Updater", font=("Sans", 16, "bold"),
            bg="#121826", fg="#f8fafc"
        ).pack(pady=(18, 4))

        self.ver_label = tk.Label(
            self, text=f"Installed Version: v{self.current_ver}",
            font=("Sans", 10), bg="#121826", fg="#94a3b8"
        )
        self.ver_label.pack()

        self.status_label = tk.Label(
            self, text="Checking for updates...", font=("Sans", 11, "bold"),
            bg="#121826", fg="#38bdf8"
        )
        self.status_label.pack(pady=(16, 6))

        self.notes_box = tk.Text(
            self, height=7, width=50, bg="#1e293b", fg="#e2e8f0",
            relief="flat", font=("Sans", 10), padx=10, pady=8
        )
        self.notes_box.pack(pady=6)
        self.notes_box.config(state="disabled")

        self.progress = ttk.Progressbar(self, mode="indeterminate", length=360)
        self.progress.pack(pady=10)

        btn_frame = tk.Frame(self, bg="#121826")
        btn_frame.pack(pady=6)

        self.install_btn = tk.Button(
            btn_frame, text="Install Update", command=self.start_install,
            bg="#2563eb", fg="white", font=("Sans", 10, "bold"),
            relief="flat", padx=16, pady=6, state="disabled"
        )
        self.install_btn.pack(side="left", padx=6)

        tk.Button(
            btn_frame, text="Check Again", command=self.check_updates,
            bg="#334155", fg="white", font=("Sans", 10),
            relief="flat", padx=14, pady=6
        ).pack(side="left", padx=6)

    def set_notes(self, text):
        self.notes_box.config(state="normal")
        self.notes_box.delete("1.0", tk.END)
        self.notes_box.insert(tk.END, text)
        self.notes_box.config(state="disabled")

    def fetch_feed(self):
        try:
            with urllib.request.urlopen(UPDATE_FEED_URL, timeout=4) as resp:
                return json.loads(resp.read().decode())
        except Exception:
            return FALLBACK_UPDATES

    def check_updates(self):
        self.current_ver = get_current_version()
        self.ver_label.config(text=f"Installed Version: v{self.current_ver}")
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
            self.set_notes("You are running the latest version of Latitude OS.")
            self.install_btn.config(state="disabled")

    def start_install(self):
        if not self.pending_update:
            return
        self.install_btn.config(state="disabled")
        self.status_label.config(text="Installing update...", fg="#facc15")
        self.progress.start(12)
        threading.Thread(target=self.run_install, daemon=True).start()

    def run_install(self):
        update = self.pending_update
        pkgs = update.get("packages", [])
        try:
            if pkgs:
                cmd = ["pkexec", "bash", "-c",
                       f"apt-get update && apt-get install -y {' '.join(pkgs)} && "
                       f"printf 'VERSION={update['version']}\nCODENAME={update['codename']}\n' > {RELEASE_FILE}"]
                subprocess.run(cmd, check=True)
            self.after(0, self.finish_install, True, "")
        except Exception as e:
            self.after(0, self.finish_install, False, str(e))

    def finish_install(self, success, err):
        self.progress.stop()
        if success:
            messagebox.showinfo("Update Complete", f"Latitude OS updated to v{self.pending_update['version']}!")
            self.check_updates()
        else:
            self.status_label.config(text="Update failed", fg="#f87171")
            messagebox.showerror("Update Error", f"Could not install update:\n{err}")
            self.install_btn.config(state="normal")


if __name__ == "__main__":
    app = LatitudeUpdater()
    app.mainloop()
