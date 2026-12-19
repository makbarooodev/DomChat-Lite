#!/usr/bin/env python3
import tkinter as tk
from tkinter import messagebox
import threading, queue, websocket

class DomChat:
    def __init__(self, root):
        self.root = root
        root.title("DomChat")
        root.geometry("520x560")
        self.events = queue.Queue()
        self.ws = None
        bar = tk.Frame(root); bar.pack(fill="x", padx=12, pady=10)
        self.host = tk.Entry(bar); self.host.insert(0, "ws://127.0.0.1:8765"); self.host.pack(side="left", fill="x", expand=True)
        tk.Button(bar, text="Hubungkan", command=self.connect).pack(side="left", padx=6)
        self.status = tk.Label(root, text="Belum terhubung", anchor="w"); self.status.pack(fill="x", padx=14)
        self.chat = tk.Frame(root); self.chat.pack(fill="both", expand=True, padx=12, pady=8)
        bottom = tk.Frame(root); bottom.pack(fill="x", padx=12, pady=12)
        self.entry = tk.Entry(bottom); self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda e: self.send())
        tk.Button(bottom, text="Kirim", command=self.send).pack(side="left", padx=6)
        root.after(100, self.poll)

    def add_line(self, text, side):
        label = tk.Label(self.chat, text=text, anchor="w" if side=="left" else "e", justify="left", wraplength=450)
        label.pack(fill="x", pady=5)

    def connect(self):
        url = self.host.get().strip()
        def worker():
            try:
                self.ws = websocket.create_connection(url, timeout=5)
                self.events.put(("status", "Terhubung"))
                while True:
                    data = self.ws.recv()
                    if data is None: break
                    self.events.put(("message", data))
            except Exception as e:
                self.events.put(("status", "Koneksi terputus: " + str(e)))
        threading.Thread(target=worker, daemon=True).start()

    def send(self):
        value = self.entry.get().strip()
        if value and self.ws:
            try:
                self.ws.send(value); self.add_line("Saya: " + value, "right"); self.entry.delete(0, "end")
            except Exception as e: self.status.config(text=str(e))

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get()
            if kind == "status": self.status.config(text=value)
            else: self.add_line("Android: " + value, "left")
        self.root.after(100, self.poll)

if __name__ == "__main__":
    root = tk.Tk(); DomChat(root); root.mainloop()
