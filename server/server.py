#!/usr/bin/env python3
import json
import socket
import sqlite3
import struct
import threading
import time
import uuid

DB = "domchat.db"
DISCOVERY_PORT = 57344
CHAT_PORT = 36533
MAX_FRAME = 65536

def init_db():
    with sqlite3.connect(DB) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY, sender TEXT NOT NULL, body TEXT NOT NULL, timestamp INTEGER NOT NULL
        )""")

def discovery():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", DISCOVERY_PORT))
    print(f"UDP discovery listening on {DISCOVERY_PORT}")
    while True:
        data, addr = sock.recvfrom(1024)
        if data.decode(errors="ignore").strip() == "DOMCHAT_DISCOVER_V1":
            sock.sendto(b"DOMCHAT_SERVER_V1", addr)

def read_exact(conn, size):
    chunks = []
    while size:
        chunk = conn.recv(size)
        if not chunk:
            raise ConnectionError("connection closed")
        chunks.append(chunk)
        size -= len(chunk)
    return b"".join(chunks)

def handle_client(conn, addr):
    with conn:
        try:
            size = struct.unpack(">I", read_exact(conn, 4))[0]
            if not 1 <= size <= MAX_FRAME:
                return
            payload = json.loads(read_exact(conn, size).decode("utf-8"))
            if payload.get("type") != "message":
                return
            msg = {
                "id": str(payload.get("id") or uuid.uuid4()),
                "sender": str(payload.get("sender") or "Unknown")[:64],
                "text": str(payload.get("text") or "")[:4000],
                "timestamp": int(payload.get("timestamp") or time.time() * 1000),
            }
            if not msg["text"].strip():
                return
            with sqlite3.connect(DB) as db:
                db.execute("INSERT OR IGNORE INTO messages VALUES (?, ?, ?, ?)",
                           (msg["id"], msg["sender"], msg["text"], msg["timestamp"]))
            raw = json.dumps(msg, ensure_ascii=False).encode("utf-8")
            conn.sendall(struct.pack(">I", len(raw)) + raw)
        except Exception as exc:
            print(f"Client {addr}: {exc}")

def chat_server():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", CHAT_PORT))
    sock.listen(32)
    print(f"TCP chat listening on {CHAT_PORT}")
    while True:
        conn, addr = sock.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()

if __name__ == "__main__":
    init_db()
    threading.Thread(target=discovery, daemon=True).start()
    chat_server()
