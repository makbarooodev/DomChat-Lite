#!/usr/bin/env python3
"""DomChat Lite desktop client for Debian."""
import json
import socket
import struct
import threading
import tkinter as tk
from tkinter import messagebox
from datetime import datetime

DISCOVERY_PORT = 57344
CHAT_PORT = 36533
MAX_FRAME = 65536
BG = "#11131b"
PANEL = "#191c27"
CARD = "#222635"
TEXT = "#f2f3f7"
MUTED = "#9aa1b5"
ACCENT = "#8b7cff"

class DomChatApp:
    def __init__(self, root):
        self.root = root
        self.root.title("DomChat Lite")
        self.root.geometry("900x620")
        self.root.minsize(640, 460)
        self.root.configure(bg=BG)
        self.host = None
        self.name = socket.gethostname()
        self.last_ids = set()
        self.build_ui()
        self.root.after(500, self.discover)
        self.root.after(1800, self.refresh_loop)

    def build_ui(self):
        top = tk.Frame(self.root, bg=PANEL, padx=22, pady=16)
        top.pack(fill="x")
        tk.Label(top, text="DomChat", bg=PANEL, fg=TEXT,
                 font=("TkDefaultFont", 20, "bold")).pack(side="left")
        self.status = tk.Label(top, text="Mencari server LAN…", bg=PANEL, fg=MUTED)
        self.status.pack(side="left", padx=18)
        tk.Button(top, text="Cari perangkat", command=self.discover,
                  bg=CARD, fg=TEXT, relief="flat", padx=12, pady=7).pack(side="right")

        body = tk.Frame(self.root, bg=BG, padx=18, pady=16)
        body.pack(fill="both", expand=True)
        self.chat = tk.Text(body, bg=BG, fg=TEXT, insertbackground=TEXT,
                            relief="flat", wrap="word", padx=12, pady=12,
                            font=("TkDefaultFont", 11), state="disabled")
        self.chat.pack(fill="both", expand=True)
        self.chat.tag_configure("sender", foreground=ACCENT, font=("TkDefaultFont", 10, "bold"))
        self.chat.tag_configure("body", foreground=TEXT, lmargin1=10, lmargin2=10, spacing3=12)
        self.chat.tag_configure("time", foreground=MUTED, font=("TkDefaultFont", 8))

        compose = tk.Frame(self.root, bg=PANEL, padx=16, pady=14)
        compose.pack(fill="x")
        self.entry = tk.Entry(compose, bg=CARD, fg=TEXT, insertbackground=TEXT,
                              relief="flat", font=("TkDefaultFont", 11))
        self.entry.pack(side="left", fill="x", expand=True, ipady=11, padx=(0, 10))
        self.entry.bind("<Return>", lambda _event: self.send())
        tk.Button(compose, text="Kirim", command=self.send, bg=ACCENT,
                  fg="white", relief="flat", padx=20, pady=9).pack(side="right")

    def request(self, payload):
        if not self.host:
            raise ConnectionError("Server belum ditemukan")
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        with socket.create_connection((self.host, CHAT_PORT), timeout=4) as conn:
            conn.settimeout(4)
            conn.sendall(struct.pack(">I", len(raw)) + raw)
            size = struct.unpack(">I", self.read_exact(conn, 4))[0]
            if not 1 <= size <= MAX_FRAME:
                raise ValueError("Respons server tidak valid")
            return json.loads(self.read_exact(conn, size).decode("utf-8"))

    @staticmethod
    def read_exact(conn, size):
        chunks = []
        while size:
            part = conn.recv(size)
            if not part:
                raise ConnectionError("Koneksi terputus")
            chunks.append(part)
            size -= len(part)
        return b"".join(chunks)

    def discover(self):
        self.status.config(text="Mencari server LAN…")
        def work():
            found = None
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                    sock.settimeout(1.5)
                    sock.sendto(b"DOMCHAT_DISCOVER_V1", ("255.255.255.255", DISCOVERY_PORT))
                    data, addr = sock.recvfrom(128)
                    if data == b"DOMCHAT_SERVER_V1":
                        found = addr[0]
            except OSError:
                pass
            self.root.after(0, lambda: self.set_host(found))
        threading.Thread(target=work, daemon=True).start()

    def set_host(self, host):
        if host:
            self.host = host
            self.status.config(text=f"Terhubung ke {host}")
            self.refresh()
        else:
            self.status.config(text="Server tidak ditemukan • pastikan satu Wi-Fi")

    def refresh_loop(self):
        if self.host:
            self.refresh()
        self.root.after(2000, self.refresh_loop)

    def refresh(self):
        def work():
            try:
                result = self.request({"type": "history"})
                messages = result.get("messages", [])
                self.root.after(0, lambda: self.render(messages))
            except Exception as exc:
                error = str(exc)
                self.root.after(0, lambda: self.status.config(text=f"Koneksi bermasalah: {error}"))
        threading.Thread(target=work, daemon=True).start()

    def render(self, messages):
        fresh = [m for m in messages if m.get("id") not in self.last_ids]
        if not fresh:
            return
        self.chat.config(state="normal")
        for msg in fresh:
            self.last_ids.add(msg.get("id"))
            stamp = datetime.fromtimestamp(msg.get("timestamp", 0) / 1000).strftime("%H:%M")
            self.chat.insert("end", f'{msg.get("sender", "Unknown")}  ', "sender")
            self.chat.insert("end", f'{stamp}\n', "time")
            self.chat.insert("end", f'{msg.get("text", "")}\n\n', "body")
        self.chat.see("end")
        self.chat.config(state="disabled")

    def send(self):
        body = self.entry.get().strip()
        if not body:
            return
        self.entry.delete(0, "end")
        def work():
            try:
                self.request({"type": "message", "sender": self.name, "text": body})
                self.refresh()
            except Exception as exc:
                error = str(exc)
                self.root.after(0, lambda: messagebox.showerror("DomChat Lite", error))
        threading.Thread(target=work, daemon=True).start()

if __name__ == "__main__":
    root = tk.Tk()
    DomChatApp(root)
    root.mainloop()
