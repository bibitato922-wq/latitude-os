#!/usr/bin/env python3
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox

BG = "#070c18"
SURFACE = "#0f172a"
CARD = "#162036"
ACCENT = "#38bdf8"
BTN_BLUE = "#2563eb"
BTN_GREEN = "#16a34a"
BTN_DARK = "#334155"
FG = "#f8fafc"
MUTED = "#94a3b8"


def run_bg(cmd):
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        messagebox.showerror("Launch Error", f"Could not launch application:\n{e}")


def get_qdbus():
    return shutil.which("qdbus-qt5") or shutil.which("qdbus") or "/usr/lib/qt5/bin/qdbus"


def apply_plasma_theme(color_scheme, wallpaper_path):
    try:
        if shutil.which("plasma-apply-colorscheme"):
            subprocess.run(["plasma-apply-colorscheme", color_scheme], check=False)
        if shutil.which("plasma-apply-wallpaperimage") and os.path.exists(wallpaper_path):
            subprocess.run(["plasma-apply-wallpaperimage", wallpaper_path], check=False)
        # Keep lock screen synced
        lock_cfg = Path.home() / ".config" / "kscreenlockerrc"
        lock_cfg.parent.mkdir(parents=True, exist_ok=True)
        lock_cfg.write_text(
            "[Greeter]\nWallpaperPlugin=org.kde.image\n\n"
            "[Greeter][Wallpaper][org.kde.image][General]\n"
            f"Image=file://{wallpaper_path}\n"
        )
    except Exception as e:
        messagebox.showerror("Theme Error", str(e))


def apply_layout_mode(mode):
    qdbus = get_qdbus()
    if mode == "dock":
        js = """
        panels().forEach(p => p.remove());
        var topBar = new Panel;
        topBar.location = "top";
        topBar.height = 30;
        var kicker = topBar.addWidget("org.kde.plasma.kickoff");
        kicker.currentConfigGroup = ["General"];
        kicker.writeConfig("icon", "/usr/share/icons/hicolor/scalable/apps/latitude-logo.svg");
        topBar.addWidget("org.kde.plasma.panelspacer");
        topBar.addWidget("org.kde.plasma.digitalclock");
        topBar.addWidget("org.kde.plasma.panelspacer");
        topBar.addWidget("org.kde.plasma.systemtray");

        var dock = new Panel;
        dock.location = "bottom";
        dock.height = 54;
        dock.alignment = "center";
        dock.minimumLength = 500;
        dock.maximumLength = 760;
        try { dock.floating = true; } catch (e) {}
        var tasks = dock.addWidget("org.kde.plasma.icontasks");
        tasks.currentConfigGroup = ["General"];
        tasks.writeConfig("launchers", [
            "applications:latitude-hub.desktop",
            "applications:latitude-store.desktop",
            "applications:latitude-notes.desktop",
            "applications:firefox-esr.desktop",
            "applications:org.kde.dolphin.desktop",
            "applications:org.kde.konsole.desktop",
            "applications:latitude-security-center.desktop",
            "applications:latitude-updater.desktop"
        ]);
        """
    else:
        js = """
        panels().forEach(p => p.remove());
        var bar = new Panel;
        bar.location = "bottom";
        bar.height = 46;
        try { bar.floating = true; } catch (e) {}
        var kicker = bar.addWidget("org.kde.plasma.kickoff");
        kicker.currentConfigGroup = ["General"];
        kicker.writeConfig("icon", "/usr/share/icons/hicolor/scalable/apps/latitude-logo.svg");
        var tasks = bar.addWidget("org.kde.plasma.icontasks");
        tasks.currentConfigGroup = ["General"];
        tasks.writeConfig("launchers", [
            "applications:latitude-hub.desktop",
            "applications:latitude-store.desktop",
            "applications:latitude-notes.desktop",
            "applications:firefox-esr.desktop",
            "applications:org.kde.dolphin.desktop",
            "applications:org.kde.konsole.desktop",
            "applications:latitude-security-center.desktop",
            "applications:latitude-updater.desktop"
        ]);
        bar.addWidget("org.kde.plasma.systemtray");
        bar.addWidget("org.kde.plasma.digitalclock");
        """
    try:
        subprocess.run(
            [qdbus, "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", js],
            check=False
        )
    except Exception as e:
        messagebox.showerror("Layout Error", str(e))


def read_mem_percent():
    try:
        info = {}
        with open("/proc/meminfo") as f:
            for line in f:
                parts = line.split(":")
                if len(parts) == 2:
                    info[parts[0]] = int(parts[1].strip().split()[0])
        total = info.get("MemTotal", 1)
        avail = info.get("MemAvailable", total)
        used = total - avail
        return (used / total) * 100.0, f"{used / 1048576:.1f} / {total / 1048576:.1f} GB"
    except Exception:
        return 0.0, "N/A"


def read_cpu_sample():
    try:
        with open("/proc/stat") as f:
            parts = list(map(int, f.readline().split()[1:8]))
        idle = parts[3] + parts[4]
        total = sum(parts)
        return idle, total
    except Exception:
        return 0, 1


class LatitudeHub(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Latitude Control Hub")
        self.geometry("820x590")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.prev_cpu = read_cpu_sample()
        self.build_ui()
        self.update_telemetry()

    def build_ui(self):
        top = tk.Frame(self, bg=SURFACE, padx=22, pady=16)
        top.pack(fill="x")
        tk.Label(top, text="LATITUDE OS 3.0  •  NOVA", font=("Sans", 16, "bold"),
                 bg=SURFACE, fg=FG).pack(anchor="w")
        tk.Label(top, text="System Control Hub, Theme Studio & Quick Launcher",
                 font=("Sans", 9), bg=SURFACE, fg=ACCENT).pack(anchor="w")

        body = tk.Frame(self, bg=BG, padx=20, pady=14)
        body.pack(fill="both", expand=True)

        # Live Telemetry Row
        tk.Label(body, text="LIVE SYSTEM TELEMETRY", font=("Sans", 9, "bold"),
                 bg=BG, fg=MUTED).pack(anchor="w", pady=(0, 6))
        stats = tk.Frame(body, bg=BG)
        stats.pack(fill="x", pady=(0, 14))
        for i in range(3):
            stats.columnconfigure(i, weight=1)

        self.cpu_val, self.cpu_bar = self.make_gauge(stats, "CPU Load", 0)
        self.ram_val, self.ram_bar = self.make_gauge(stats, "Memory (RAM)", 1)
        self.dsk_val, self.dsk_bar = self.make_gauge(stats, "Storage (/)", 2)

        # Theme Studio
        tk.Label(body, text="APPEARANCE & WALLPAPER STUDIO", font=("Sans", 9, "bold"),
                 bg=BG, fg=MUTED).pack(anchor="w", pady=(4, 6))
        themes = tk.Frame(body, bg=BG)
        themes.pack(fill="x", pady=(0, 12))

        theme_presets = [
            ("Nova Aurora (Dark)", "BreezeDark", "/usr/share/backgrounds/latitude/wallpaper-aurora.png", "#1d4ed8"),
            ("Cyber Neon (Dark)", "BreezeDark", "/usr/share/backgrounds/latitude/wallpaper-cyber.png", "#7c3aed"),
            ("Arctic Frost (Light)", "BreezeLight", "/usr/share/backgrounds/latitude/wallpaper-arctic.png", "#0284c7"),
        ]
        if os.path.exists("/usr/share/backgrounds/latitude/wallpaper-husky-custom.png"):
            theme_presets.append(
                ("My Husky Photo", "BreezeDark", "/usr/share/backgrounds/latitude/wallpaper-husky-custom.png", "#0f766e")
            )

        for label, scheme, wp, color in theme_presets:
            tk.Button(
                themes, text=label, bg=color, fg=FG, font=("Sans", 9, "bold"),
                relief="flat", padx=14, pady=9, cursor="hand2",
                command=lambda s=scheme, w=wp: apply_plasma_theme(s, w)
            ).pack(side="left", padx=(0, 10))

        # Layout Switcher
        tk.Label(body, text="DESKTOP LAYOUT", font=("Sans", 9, "bold"),
                 bg=BG, fg=MUTED).pack(anchor="w", pady=(4, 6))
        lay = tk.Frame(body, bg=BG)
        lay.pack(fill="x", pady=(0, 14))
        tk.Button(lay, text="Nova Floating Dock + Top Bar", bg=CARD, fg=FG,
                  font=("Sans", 9, "bold"), relief="flat", padx=14, pady=8, cursor="hand2",
                  command=lambda: apply_layout_mode("dock")).pack(side="left", padx=(0, 10))
        tk.Button(lay, text="Classic Bottom Taskbar", bg=CARD, fg=FG,
                  font=("Sans", 9, "bold"), relief="flat", padx=14, pady=8, cursor="hand2",
                  command=lambda: apply_layout_mode("classic")).pack(side="left", padx=(0, 10))
        tk.Button(lay, text="KDE Full System Settings", bg=BTN_DARK, fg=FG,
                  font=("Sans", 9), relief="flat", padx=14, pady=8, cursor="hand2",
                  command=lambda: run_bg(["systemsettings5"])).pack(side="left")

        # Quick App Suite
        tk.Label(body, text="LATITUDE OS APP SUITE", font=("Sans", 9, "bold"),
                 bg=BG, fg=MUTED).pack(anchor="w", pady=(4, 6))
        grid = tk.Frame(body, bg=BG)
        grid.pack(fill="both", expand=True)
        for c in range(3):
            grid.columnconfigure(c, weight=1)

        apps = [
            ("Latitude App Store", "Install curated apps in 1 click", [sys.executable, __file__, "--store"]),
            ("Latitude Notes", "Fast dark-mode scratchpad", [sys.executable, __file__, "--notes"]),
            ("Security Center", "Firewall, audit & privacy", ["/usr/local/bin/latitude-security-center"]),
            ("Latitude Updater", "Rollouts & security patches", ["/usr/local/bin/latitude-updater"]),
            ("System Monitor", "Processes & live graphs", ["plasma-systemmonitor"]),
            ("System Backup", "Timeshift recovery snapshots", ["pkexec", "timeshift-gtk"]),
        ]
        for idx, (title, desc, cmd) in enumerate(apps):
            r, c = divmod(idx, 3)
            card = tk.Frame(grid, bg=CARD, padx=12, pady=10)
            card.grid(row=r, column=c, sticky="nsew", padx=5, pady=5)
            tk.Label(card, text=title, font=("Sans", 10, "bold"), bg=CARD, fg=FG).pack(anchor="w")
            tk.Label(card, text=desc, font=("Sans", 8), bg=CARD, fg=MUTED).pack(anchor="w", pady=(2, 8))
            tk.Button(card, text="Open", bg=BTN_BLUE, fg=FG, font=("Sans", 8, "bold"),
                      relief="flat", padx=12, pady=4, cursor="hand2",
                      command=lambda x=cmd: run_bg(x)).pack(anchor="w")

    def make_gauge(self, parent, title, col):
        box = tk.Frame(parent, bg=CARD, padx=14, pady=10)
        box.grid(row=0, column=col, sticky="nsew", padx=5)
        tk.Label(box, text=title, font=("Sans", 9), bg=CARD, fg=MUTED).pack(anchor="w")
        val = tk.Label(box, text="...", font=("Sans", 11, "bold"), bg=CARD, fg=FG)
        val.pack(anchor="w", pady=(2, 6))
        bar = ttk.Progressbar(box, mode="determinate", maximum=100)
        bar.pack(fill="x")
        return val, bar

    def update_telemetry(self):
        cur_idle, cur_total = read_cpu_sample()
        p_idle, p_total = self.prev_cpu
        d_total = max(1, cur_total - p_total)
        d_idle = cur_idle - p_idle
        cpu_pct = max(0.0, min(100.0, (1.0 - d_idle / d_total) * 100.0))
        self.prev_cpu = (cur_idle, cur_total)

        ram_pct, ram_txt = read_mem_percent()
        du = shutil.disk_usage("/")
        dsk_pct = (du.used / du.total) * 100.0
        dsk_txt = f"{du.used / 1e9:.1f} / {du.total / 1e9:.1f} GB"

        self.cpu_val.config(text=f"{cpu_pct:.0f}%")
        self.cpu_bar["value"] = cpu_pct
        self.ram_val.config(text=f"{ram_pct:.0f}% ({ram_txt})")
        self.ram_bar["value"] = ram_pct
        self.dsk_val.config(text=f"{dsk_pct:.0f}% ({dsk_txt})")
        self.dsk_bar["value"] = dsk_pct
        self.after(1500, self.update_telemetry)


CATALOG = [
    ("GIMP", "Creative", "Pro image editing & graphic design", "apt", "gimp", "gimp"),
    ("Blender", "Creative", "3D modeling, sculpting & animation", "apt", "blender", "blender"),
    ("Kdenlive", "Creative", "Multi-track video editor", "apt", "kdenlive", "kdenlive"),
    ("OBS Studio", "Creative", "Screen recording & livestreaming", "apt", "obs-studio", "obs"),
    ("Audacity", "Creative", "Audio recording & editing studio", "apt", "audacity", "audacity"),
    ("Geany IDE", "Coding", "Fast lightweight code editor", "apt", "geany", "geany"),
    ("Godot Engine", "Coding", "Open-source 2D & 3D game engine", "apt", "godot3", "godot3"),
    ("LibreOffice", "Productivity", "Full office suite (Docs, Sheets, Slides)", "apt", "libreoffice", "libreoffice"),
    ("Discord", "Apps", "Voice, video & community chat (Flatpak)", "flatpak", "com.discordapp.Discord", "discord"),
    ("Spotify", "Apps", "Music & podcast streaming (Flatpak)", "flatpak", "com.spotify.Client", "spotify"),
]


class LatitudeStore(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Latitude App Store")
        self.geometry("760x580")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.busy = False
        self.build_ui()

    def build_ui(self):
        top = tk.Frame(self, bg=SURFACE, padx=20, pady=14)
        top.pack(fill="x")
        tk.Label(top, text="LATITUDE APP STORE", font=("Sans", 15, "bold"),
                 bg=SURFACE, fg=FG).pack(anchor="w")
        self.status = tk.Label(top, text="Curated one-click software for Latitude OS",
                               font=("Sans", 9), bg=SURFACE, fg=ACCENT)
        self.status.pack(anchor="w")

        self.progress = ttk.Progressbar(self, mode="indeterminate")
        self.progress.pack(fill="x", padx=20, pady=(10, 4))

        container = tk.Frame(self, bg=BG, padx=20, pady=8)
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(container, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        self.list_frame = tk.Frame(canvas, bg=BG)
        self.list_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.list_frame, anchor="nw", width=695)
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.render_catalog()

    def render_catalog(self):
        for w in self.list_frame.winfo_children():
            w.destroy()
        for name, cat, desc, kind, pkg, binary in CATALOG:
            installed = bool(shutil.which(binary))
            row = tk.Frame(self.list_frame, bg=CARD, padx=14, pady=10)
            row.pack(fill="x", pady=4)
            info = tk.Frame(row, bg=CARD)
            info.pack(side="left", fill="x", expand=True)
            tk.Label(info, text=f"{name}   [{cat}]", font=("Sans", 10, "bold"), bg=CARD, fg=FG).pack(anchor="w")
            tk.Label(info, text=desc, font=("Sans", 8), bg=CARD, fg=MUTED).pack(anchor="w")
            if installed:
                tk.Label(row, text="Installed", bg="#064e3b", fg="#6ee7b7",
                         font=("Sans", 9, "bold"), padx=12, pady=5).pack(side="right")
            else:
                tk.Button(row, text="Install", bg=BTN_BLUE, fg=FG, font=("Sans", 9, "bold"),
                          relief="flat", padx=14, pady=5, cursor="hand2",
                          command=lambda n=name, k=kind, p=pkg: self.install_pkg(n, k, p)).pack(side="right")

    def install_pkg(self, name, kind, pkg):
        if self.busy:
            return
        if not re.fullmatch(r"[A-Za-z0-9._\-]+", pkg):
            return
        self.busy = True
        self.status.config(text=f"Installing {name}... (enter admin password if prompted)", fg="#facc15")
        self.progress.start(10)
        threading.Thread(target=self.run_install, args=(name, kind, pkg), daemon=True).start()

    def run_install(self, name, kind, pkg):
        try:
            if kind == "apt":
                cmd = ["pkexec", "bash", "-c", f"apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y {pkg}"]
            else:
                cmd = ["flatpak", "install", "-y", "flathub", pkg]
            subprocess.run(cmd, check=True)
            self.after(0, self.done_install, True, f"{name} installed successfully!")
        except Exception as e:
            self.after(0, self.done_install, False, str(e))

    def done_install(self, ok, msg):
        self.busy = False
        self.progress.stop()
        if ok:
            self.status.config(text=msg, fg="#4ade80")
            messagebox.showinfo("Latitude App Store", msg)
            self.render_catalog()
        else:
            self.status.config(text="Installation failed or cancelled", fg="#f87171")
            messagebox.showerror("Install Error", msg)


class LatitudeNotes(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Latitude Notes")
        self.geometry("760x520")
        self.configure(bg=BG)
        self.notes_dir = Path.home() / ".local" / "share" / "latitude-notes"
        self.notes_dir.mkdir(parents=True, exist_ok=True)
        self.current_file = None
        self.build_ui()
        self.load_list()

    def build_ui(self):
        side = tk.Frame(self, bg=SURFACE, width=210, padx=10, pady=12)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        tk.Label(side, text="LATITUDE NOTES", font=("Sans", 11, "bold"), bg=SURFACE, fg=ACCENT).pack(anchor="w", pady=(0, 10))
        tk.Button(side, text="+ New Note", bg=BTN_BLUE, fg=FG, font=("Sans", 9, "bold"),
                  relief="flat", pady=6, cursor="hand2", command=self.new_note).pack(fill="x", pady=(0, 8))

        self.listbox = tk.Listbox(side, bg=CARD, fg=FG, selectbackground=BTN_BLUE,
                                  relief="flat", highlightthickness=0, font=("Sans", 9))
        self.listbox.pack(fill="both", expand=True, pady=(0, 8))
        self.listbox.bind("<<ListboxSelect>>", self.open_selected)

        tk.Button(side, text="Delete Selected", bg="#991b1b", fg=FG, font=("Sans", 8, "bold"),
                  relief="flat", pady=5, cursor="hand2", command=self.delete_note).pack(fill="x")

        main = tk.Frame(self, bg=BG, padx=14, pady=12)
        main.pack(side="right", fill="both", expand=True)

        self.title_lbl = tk.Label(main, text="Welcome Note", font=("Sans", 12, "bold"), bg=BG, fg=FG)
        self.title_lbl.pack(anchor="w", pady=(0, 8))

        self.editor = tk.Text(main, bg=SURFACE, fg=FG, insertbackground=ACCENT,
                              relief="flat", font=("Sans", 11), padx=12, pady=10, wrap="word")
        self.editor.pack(fill="both", expand=True)
        self.editor.bind("<KeyRelease>", self.on_edit)

        self.footer = tk.Label(main, text="0 words  •  Auto-saved", font=("Sans", 8), bg=BG, fg=MUTED)
        self.footer.pack(anchor="e", pady=(6, 0))

    def load_list(self):
        files = sorted(self.notes_dir.glob("*.txt"))
        if not files:
            welcome = self.notes_dir / "Welcome-to-Latitude-OS.txt"
            welcome.write_text("Welcome to Latitude Notes!\n\nYour notes auto-save here automatically.\n")
            files = [welcome]
        self.listbox.delete(0, tk.END)
        for f in files:
            self.listbox.insert(tk.END, f.stem)
        self.listbox.selection_set(0)
        self.open_file(files[0])

    def open_selected(self, _=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        name = self.listbox.get(sel[0])
        self.open_file(self.notes_dir / f"{name}.txt")

    def open_file(self, path):
        self.current_file = path
        self.title_lbl.config(text=path.stem.replace("-", " "))
        self.editor.delete("1.0", tk.END)
        if path.exists():
            self.editor.insert("1.0", path.read_text())
        self.update_count()

    def new_note(self):
        stamp = time.strftime("Note-%Y%m%d-%H%M%S")
        path = self.notes_dir / f"{stamp}.txt"
        path.write_text("")
        self.load_list()
        idx = list(self.listbox.get(0, tk.END)).index(stamp)
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(idx)
        self.open_file(path)

    def delete_note(self):
        if self.current_file and self.current_file.exists():
            self.current_file.unlink()
            self.load_list()

    def on_edit(self, _=None):
        if self.current_file:
            self.current_file.write_text(self.editor.get("1.0", "end-1c"))
        self.update_count()

    def update_count(self):
        words = len(self.editor.get("1.0", "end-1c").split())
        self.footer.config(text=f"{words} words  •  Auto-saved")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "--hub"
    if mode == "--store":
        LatitudeStore().mainloop()
    elif mode == "--notes":
        LatitudeNotes().mainloop()
    else:
        LatitudeHub().mainloop()
