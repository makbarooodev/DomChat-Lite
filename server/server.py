#!/usr/bin/env python3
import base64, json, mimetypes, os, re, socket, sqlite3, struct, threading, time, uuid
from pathlib import Path

DB = "domchat.db"
FILES = Path("files")
DISCOVERY_PORT = 57344
CHAT_PORT = 36533
MAX_FRAME = 18 * 1024 * 1024
MAX_FILE = 12 * 1024 * 1024

def init_db():
    FILES.mkdir(exist_ok=True)
    with sqlite3.connect(DB) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY, sender TEXT NOT NULL, body TEXT NOT NULL, timestamp INTEGER NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS attachments (
            id TEXT PRIMARY KEY, message_id TEXT NOT NULL UNIQUE, filename TEXT NOT NULL,
            mime TEXT NOT NULL, size INTEGER NOT NULL, disk_name TEXT NOT NULL
        )""")

def discovery():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", DISCOVERY_PORT))
    while True:
        data, addr = sock.recvfrom(1024)
        if data.decode(errors="ignore").strip() == "DOMCHAT_DISCOVER_V1":
            sock.sendto(b"DOMCHAT_SERVER_V1", addr)

def read_exact(conn, size):
    chunks = []
    while size:
        chunk = conn.recv(size)
        if not chunk: raise ConnectionError("connection closed")
        chunks.append(chunk); size -= len(chunk)
    return b"".join(chunks)

def send_json(conn, payload):
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if len(raw) > MAX_FRAME: raise ValueError("response too large")
    conn.sendall(struct.pack(">I", len(raw)) + raw)

def message_rows():
    with sqlite3.connect(DB) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("""SELECT m.id,m.sender,m.body,m.timestamp,a.id AS file_id,
            a.filename,a.mime,a.size FROM messages m LEFT JOIN attachments a
            ON a.message_id=m.id ORDER BY m.timestamp DESC LIMIT 100""").fetchall()
    return [{
        "id": r["id"], "sender": r["sender"], "text": r["body"], "timestamp": r["timestamp"],
        "attachment": None if not r["file_id"] else {
            "id": r["file_id"], "filename": r["filename"], "mime": r["mime"], "size": r["size"]
        }
    } for r in reversed(rows)]

def handle_client(conn, addr):
    with conn:
        try:
            size = struct.unpack(">I", read_exact(conn, 4))[0]
            if not 1 <= size <= MAX_FRAME: return
            payload = json.loads(read_exact(conn, size).decode("utf-8"))
            kind = payload.get("type")
            if kind == "history":
                send_json(conn, {"type":"history", "messages":message_rows()}); return
            if kind == "message":
                msg = {"id":str(payload.get("id") or uuid.uuid4()),
                       "sender":str(payload.get("sender") or "Unknown")[:64],
                       "text":str(payload.get("text") or "")[:4000],
                       "timestamp":int(payload.get("timestamp") or time.time()*1000)}
                if not msg["text"].strip():
                    send_json(conn, {"type":"error","error":"empty message"}); return
                with sqlite3.connect(DB) as db:
                    db.execute("INSERT OR IGNORE INTO messages VALUES (?,?,?,?)",
                               (msg["id"],msg["sender"],msg["text"],msg["timestamp"]))
                msg["attachment"] = None
                send_json(conn,msg); return
            if kind == "upload":
                raw = base64.b64decode(payload.get("data",""), validate=True)
                if not raw or len(raw) > MAX_FILE: raise ValueError("file size must be 1..12 MB")
                original = Path(str(payload.get("filename") or "file.bin")).name
                original = re.sub(r"[^A-Za-z0-9._() -]", "_", original)[:160] or "file.bin"
                file_id = str(uuid.uuid4())
                disk_name = file_id + Path(original).suffix[:16]
                (FILES / disk_name).write_bytes(raw)
                msg_id = str(uuid.uuid4())
                sender = str(payload.get("sender") or "Unknown")[:64]
                mime = str(payload.get("mime") or mimetypes.guess_type(original)[0] or "application/octet-stream")[:120]
                stamp = int(time.time()*1000)
                with sqlite3.connect(DB) as db:
                    db.execute("INSERT INTO messages VALUES (?,?,?,?)",(msg_id,sender,"",stamp))
                    db.execute("INSERT INTO attachments VALUES (?,?,?,?,?,?)",
                               (file_id,msg_id,original,mime,len(raw),disk_name))
                send_json(conn,{"id":msg_id,"sender":sender,"text":"","timestamp":stamp,
                                "attachment":{"id":file_id,"filename":original,"mime":mime,"size":len(raw)}}); return
            if kind == "download":
                file_id = str(payload.get("id") or "")
                with sqlite3.connect(DB) as db:
                    row = db.execute("SELECT filename,mime,disk_name FROM attachments WHERE id=?",(file_id,)).fetchone()
                if not row: send_json(conn,{"type":"error","error":"file not found"}); return
                data = base64.b64encode((FILES/row[2]).read_bytes()).decode("ascii")
                send_json(conn,{"filename":row[0],"mime":row[1],"data":data}); return
            send_json(conn,{"type":"error","error":"unsupported request"})
        except Exception as exc:
            print(f"Client {addr}: {exc}")

def chat_server():
    sock=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    sock.bind(("0.0.0.0",CHAT_PORT)); sock.listen(32)
    while True:
        conn,addr=sock.accept()
        threading.Thread(target=handle_client,args=(conn,addr),daemon=True).start()

if __name__=="__main__":
    init_db()
    threading.Thread(target=discovery,daemon=True).start()
    chat_server()
