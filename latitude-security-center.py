#!/usr/bin/env python3
import datetime
import math
import os
import re
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox

REPORT_PATH = os.path.expanduser("~/Desktop/latitude-security-report.txt")


def run_cmd(cmd):
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return res.stdout.strip() or res.stderr.strip()
    except Exception as e:
        return f"Unavailable ({e})"


class LatitudeSecurityCenter(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Latitude Security Center")
        self.geometry("760x560")
        self.configure(bg="#0b1120")
        self.resizable(False, False)

        self.authorized = tk.BooleanVar(value=False)
        self.configure_styles()
        self.build_ui()
        self.refresh_status()

    def configure_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TNotebook", background="#0b1120", borderwidth=0)
        style.configure("TNotebook.Tab", background="#1e293b", foreground="#cbd5e1",
                        padding=[14, 8], font=("Sans", 10, "bold"))
        style.map("TNotebook.Tab",
                  background=[("selected", "#2563eb")],
                  foreground=[("selected", "#ffffff")])

    def build_ui(self):
        # Header
        header = tk.Frame(self, bg="#0f172a", pady=14, padx=18)
        header.pack(fill="x")
        tk.Label(header, text="LATITUDE SECURITY CENTER", font=("Sans", 15, "bold"),
                 bg="#0f172a", fg="#f8fafc").pack(anchor="w")
        tk.Label(header, text="Defensive System Protection, Privacy Controls & Authorized Local Auditing",
                 font=("Sans", 9), bg="#0f172a", fg="#38bdf8").pack(anchor="w")

        # Authorization Banner
        auth_bar = tk.Frame(self, bg="#172554", padx=14, pady=8)
        auth_bar.pack(fill="x")
        tk.Checkbutton(
            auth_bar,
            text="I confirm I will use auditing & diagnostic tools ONLY on systems/networks I own or have explicit written authorization to inspect.",
            variable=self.authorized, bg="#172554", fg="#e2e8f0",
            selectcolor="#0f172a", activebackground="#172554", activeforeground="#ffffff",
            font=("Sans", 9, "bold")
        ).pack(anchor="w")

        # Tabs
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=14, pady=12)

        self.tab_dash = tk.Frame(self.tabs, bg="#0f172a", padx=16, pady=14)
        self.tab_audit = tk.Frame(self.tabs, bg="#0f172a", padx=16, pady=14)
        self.tab_pass = tk.Frame(self.tabs, bg="#0f172a", padx=16, pady=14)
        self.tab_tools = tk.Frame(self.tabs, bg="#0f172a", padx=16, pady=14)

        self.tabs.add(self.tab_dash, text="Overview & Firewall")
        self.tabs.add(self.tab_audit, text="Audit & Reports")
        self.tabs.add(self.tab_pass, text="Password Auditor")
        self.tabs.add(self.tab_tools, text="Security Toolkit")

        self.build_dashboard_tab()
        self.build_audit_tab()
        self.build_password_tab()
        self.build_tools_tab()

    def build_dashboard_tab(self):
        cards = tk.Frame(self.tab_dash, bg="#0f172a")
        cards.pack(fill="x", pady=(0, 12))

        self.fw_label = self.make_card(cards, "Firewall (UFW)", "Checking...", 0)
        self.aa_label = self.make_card(cards, "AppArmor MAC", "Checking...", 1)
        self.f2b_label = self.make_card(cards, "Fail2ban Monitor", "Checking...", 2)

        btn_row = tk.Frame(self.tab_dash, bg="#0f172a")
        btn_row.pack(fill="x", pady=(0, 12))

        self.make_btn(btn_row, "Refresh Status", self.refresh_status, "#334155").pack(side="left", padx=(0, 8))
        self.make_btn(btn_row, "Enable Firewall (Safe Defaults)", self.enable_firewall, "#16a34a").pack(side="left", padx=8)
        self.make_btn(btn_row, "Open Firewall Manager (GUFW)", lambda: self.launch_app(["gufw"]), "#2563eb").pack(side="left", padx=8)

        tk.Label(self.tab_dash, text="Active Local Listening Ports (ss -tuln):",
                 font=("Sans", 10, "bold"), bg="#0f172a", fg="#cbd5e1").pack(anchor="w", pady=(6, 4))

        self.ports_box = tk.Text(self.tab_dash, height=11, bg="#020617", fg="#38bdf8",
                                 font=("Monospace", 9), relief="flat", padx=10, pady=8)
        self.ports_box.pack(fill="both", expand=True)

    def build_audit_tab(self):
        tk.Label(self.tab_audit, text="Local System Security Audit & Report Generator",
                 font=("Sans", 12, "bold"), bg="#0f172a", fg="#f8fafc").pack(anchor="w")
        tk.Label(self.tab_audit,
                 text="Runs Lynis locally to inspect kernel hardening, file permissions, firewall rules, and packages, then exports a report to your Desktop.",
                 font=("Sans", 9), bg="#0f172a", fg="#94a3b8", wraplength=680, justify="left").pack(anchor="w", pady=(4, 12))

        self.audit_btn = self.make_btn(self.tab_audit, "Run Local Hardening Audit & Save Report", self.start_audit, "#2563eb")
        self.audit_btn.pack(anchor="w", pady=(0, 10))

        self.audit_progress = ttk.Progressbar(self.tab_audit, mode="indeterminate", length=690)
        self.audit_progress.pack(fill="x", pady=(0, 10))

        self.audit_output = tk.Text(self.tab_audit, height=13, bg="#020617", fg="#e2e8f0",
                                    font=("Monospace", 9), relief="flat", padx=10, pady=8)
        self.audit_output.pack(fill="both", expand=True)

    def build_password_tab(self):
        tk.Label(self.tab_pass, text="Offline Password Strength & Entropy Auditor",
                 font=("Sans", 12, "bold"), bg="#0f172a", fg="#f8fafc").pack(anchor="w")
        tk.Label(self.tab_pass,
                 text="Evaluates your password's length, character diversity, and estimated entropy completely offline. Nothing is saved or transmitted.",
                 font=("Sans", 9), bg="#0f172a", fg="#94a3b8", wraplength=680, justify="left").pack(anchor="w", pady=(4, 14))

        self.pw_var = tk.StringVar()
        self.pw_var.trace_add("write", lambda *_: self.evaluate_password())
        self.show_pw = tk.BooleanVar(value=False)

        entry_row = tk.Frame(self.tab_pass, bg="#0f172a")
        entry_row.pack(fill="x", pady=(0, 10))
        self.pw_entry = tk.Entry(entry_row, textvariable=self.pw_var, show="*", width=44,
                                 bg="#1e293b", fg="#f8fafc", insertbackground="#f8fafc",
                                 font=("Sans", 12), relief="flat")
        self.pw_entry.pack(side="left", ipady=6, padx=(0, 10))

        tk.Checkbutton(entry_row, text="Show", variable=self.show_pw, command=self.toggle_pw_visibility,
                       bg="#0f172a", fg="#cbd5e1", selectcolor="#1e293b",
                       activebackground="#0f172a", activeforeground="#ffffff").pack(side="left")

        self.pw_score_label = tk.Label(self.tab_pass, text="Strength: Enter a password to test",
                                       font=("Sans", 12, "bold"), bg="#0f172a", fg="#94a3b8")
        self.pw_score_label.pack(anchor="w", pady=(6, 6))

        self.pw_details = tk.Text(self.tab_pass, height=10, bg="#020617", fg="#e2e8f0",
                                  font=("Sans", 10), relief="flat", padx=12, pady=10)
        self.pw_details.pack(fill="both", expand=True)
        self.pw_details.config(state="disabled")

    def build_tools_tab(self):
        tk.Label(self.tab_tools, text="Built-in Defensive & Forensic Utilities",
                 font=("Sans", 12, "bold"), bg="#0f172a", fg="#f8fafc").pack(anchor="w", pady=(0, 10))

        tools = [
            ("Firewall Manager (GUFW)", "Manage inbound/outbound rules and security profiles", ["gufw"]),
            ("Antivirus Scanner (ClamTk)", "Scan local files and downloads for malware", ["clamtk"]),
            ("Network Traffic Analyzer (Wireshark)", "Inspect local packets on authorized interfaces", ["wireshark"]),
            ("System Backup & Snapshots (Timeshift)", "Create and restore full system recovery snapshots", ["pkexec", "timeshift-gtk"]),
            ("System Monitor", "Inspect live processes, CPU, RAM, and network activity", ["plasma-systemmonitor"]),
            ("Forensics & Integrity Terminal", "Open Konsole with SleuthKit, ExifTool, Lynis & Rkhunter ready",
             ["konsole", "-e", "bash", "-c", "echo 'Latitude Defensive CLI Tools: lynis, rkhunter, tsk_recover, exiftool, tcpdump, ufw'; exec bash"])
        ]

        for name, desc, cmd in tools:
            row = tk.Frame(self.tab_tools, bg="#1e293b", padx=12, pady=8)
            row.pack(fill="x", pady=4)
            info = tk.Frame(row, bg="#1e293b")
            info.pack(side="left", fill="x", expand=True)
            tk.Label(info, text=name, font=("Sans", 10, "bold"), bg="#1e293b", fg="#f8fafc").pack(anchor="w")
            tk.Label(info, text=desc, font=("Sans", 8), bg="#1e293b", fg="#94a3b8").pack(anchor="w")
            self.make_btn(row, "Launch", lambda c=cmd: self.launch_app(c), "#2563eb").pack(side="right")

    def make_card(self, parent, title, val, col):
        card = tk.Frame(parent, bg="#1e293b", padx=14, pady=10)
        card.grid(row=0, column=col, sticky="nsew", padx=5)
        parent.columnconfigure(col, weight=1)
        tk.Label(card, text=title, font=("Sans", 9), bg="#1e293b", fg="#94a3b8").pack(anchor="w")
        lbl = tk.Label(card, text=val, font=("Sans", 11, "bold"), bg="#1e293b", fg="#f8fafc")
        lbl.pack(anchor="w", pady=(4, 0))
        return lbl

    def make_btn(self, parent, text, cmd, bg):
        return tk.Button(parent, text=text, command=cmd, bg=bg, fg="#ffffff",
                         font=("Sans", 9, "bold"), relief="flat", padx=12, pady=6, cursor="hand2")

    def launch_app(self, cmd):
        if not self.authorized.get():
            messagebox.showwarning("Authorization Required",
                                   "Please check the authorization confirmation box at the top before launching auditing tools.")
            return
        try:
            subprocess.Popen(cmd)
        except Exception as e:
            messagebox.showerror("Launch Error", f"Could not launch tool:\n{e}")

    def refresh_status(self):
        ufw = run_cmd(["systemctl", "is-active", "ufw"])
        aa = run_cmd(["systemctl", "is-active", "apparmor"])
        f2b = run_cmd(["systemctl", "is-active", "fail2ban"])

        self.fw_label.config(text=ufw.upper(), fg="#4ade80" if ufw == "active" else "#f87171")
        self.aa_label.config(text=aa.upper(), fg="#4ade80" if aa == "active" else "#facc15")
        self.f2b_label.config(text=f2b.upper(), fg="#4ade80" if f2b == "active" else "#facc15")

        ports = run_cmd(["ss", "-tuln"])
        self.ports_box.config(state="normal")
        self.ports_box.delete("1.0", tk.END)
        self.ports_box.insert(tk.END, ports)
        self.ports_box.config(state="disabled")

    def enable_firewall(self):
        try:
            subprocess.run(["pkexec", "bash", "-c", "ufw default deny incoming && ufw default allow outgoing && ufw --force enable"], check=True)
            messagebox.showinfo("Firewall Enabled", "UFW firewall is now active with safe defaults (deny incoming, allow outgoing).")
            self.refresh_status()
        except Exception as e:
            messagebox.showerror("Firewall Error", f"Could not enable firewall:\n{e}")

    def start_audit(self):
        if not self.authorized.get():
            messagebox.showwarning("Authorization Required",
                                   "Please check the authorization confirmation box at the top before running an audit.")
            return
        self.audit_btn.config(state="disabled")
        self.audit_progress.start(10)
        self.audit_output.delete("1.0", tk.END)
        self.audit_output.insert(tk.END, "Running local Lynis system hardening audit (requires administrator password)...\n")
        threading.Thread(target=self.run_audit_thread, daemon=True).start()

    def run_audit_thread(self):
        try:
            res = subprocess.run(
                ["pkexec", "lynis", "audit", "system", "--quick", "--no-colors"],
                capture_output=True, text=True
            )
            stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            report_text = f"Latitude OS Local Security Audit Report ({stamp})\n{'='*60}\n{res.stdout}\n"
            with open(REPORT_PATH, "w") as f:
                f.write(report_text)
            self.after(0, self.finish_audit, True, report_text)
        except Exception as e:
            self.after(0, self.finish_audit, False, str(e))

    def finish_audit(self, ok, text):
        self.audit_progress.stop()
        self.audit_btn.config(state="normal")
        self.audit_output.delete("1.0", tk.END)
        if ok:
            self.audit_output.insert(tk.END, f"Report saved to: {REPORT_PATH}\n\n" + text[-6000:])
            messagebox.showinfo("Audit Complete", f"Local security audit finished.\nSaved to {REPORT_PATH}")
        else:
            self.audit_output.insert(tk.END, f"Audit failed or cancelled:\n{text}")

    def toggle_pw_visibility(self):
        self.pw_entry.config(show="" if self.show_pw.get() else "*")

    def evaluate_password(self):
        pw = self.pw_var.get()
        if not pw:
            self.pw_score_label.config(text="Strength: Enter a password to test", fg="#94a3b8")
            self.set_pw_details("")
            return

        pool = 0
        checks = []
        if re.search(r"[a-z]", pw):
            pool += 26; checks.append("[OK] Contains lowercase letters")
        else:
            checks.append("[TIP] Add lowercase letters")
        if re.search(r"[A-Z]", pw):
            pool += 26; checks.append("[OK] Contains uppercase letters")
        else:
            checks.append("[TIP] Add uppercase letters")
        if re.search(r"[0-9]", pw):
            pool += 10; checks.append("[OK] Contains numbers")
        else:
            checks.append("[TIP] Add numbers")
        if re.search(r"[^a-zA-Z0-9]", pw):
            pool += 32; checks.append("[OK] Contains special symbols")
        else:
            checks.append("[TIP] Add special symbols")

        entropy = len(pw) * math.log2(pool) if pool else 0
        if len(pw) < 12:
            checks.append("[TIP] Use at least 12-16 characters")
        else:
            checks.append(f"[OK] Good length ({len(pw)} characters)")

        if entropy < 40:
            rating, color = "Weak", "#f87171"
        elif entropy < 60:
            rating, color = "Moderate", "#facc15"
        elif entropy < 80:
            rating, color = "Strong", "#38bdf8"
        else:
            rating, color = "Very Strong", "#4ade80"

        self.pw_score_label.config(text=f"Strength: {rating} (~{entropy:.1f} bits of entropy)", fg=color)
        self.set_pw_details("\n".join(checks))

    def set_pw_details(self, text):
        self.pw_details.config(state="normal")
        self.pw_details.delete("1.0", tk.END)
        self.pw_details.insert(tk.END, text)
        self.pw_details.config(state="disabled")


if __name__ == "__main__":
    app = LatitudeSecurityCenter()
    app.mainloop()
