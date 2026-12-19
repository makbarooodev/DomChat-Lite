#!/usr/bin/env python3
"""DomChat Lite desktop client."""
import base64, json, mimetypes, queue, socket, struct, threading, tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from datetime import datetime

DISCOVERY_PORT=57344
CHAT_PORT=36533
MAX_FRAME=18*1024*1024
MAX_FILE=12*1024*1024
BG="#10111a"; PANEL="#191b29"; TEXT="#f5f4ff"; MUTED="#9b9bb3"
PURPLE="#8b5cf6"

class DomChatApp:
    def __init__(self,root):
        self.root=root
        self.root.title("DomChat Lite")
        self.root.geometry("940x680")
        self.root.minsize(680,480)
        self.root.configure(bg=BG)
        self.host=None
        self.name=socket.gethostname()
        self.messages_by_id={}
        self.events=queue.Queue()
        self.refresh_running=False
        self.discover_running=False
        self.downloads=Path.home()/"Downloads"/"DomChat Lite"
        self.downloads.mkdir(parents=True,exist_ok=True)
        self.build_ui()
        self.root.after(300,self.discover)
        self.root.after(1200,self.refresh_loop)
        self.root.after(100,self.process_events)

    def build_ui(self):
        top=tk.Frame(self.root,bg=PANEL,padx=22,pady=15)
        top.pack(fill="x")
        tk.Label(top,text="DC",bg=PANEL,fg=PURPLE,font=("TkDefaultFont",28,"bold")).pack(side="left",padx=(0,10))
        tk.Label(top,text="DomChat Lite",bg=PANEL,fg=TEXT,font=("TkDefaultFont",19,"bold")).pack(side="left")
        self.status=tk.Label(top,text="Mencari perangkat LAN...",bg=PANEL,fg=MUTED)
        self.status.pack(side="left",padx=18)
        tk.Button(top,text="Cari perangkat",command=self.discover,bg="#29263d",fg=TEXT,relief="flat",padx=12,pady=7).pack(side="right")

        area=tk.Frame(self.root,bg=BG,padx=18,pady=14)
        area.pack(fill="both",expand=True)
        self.chat=tk.Text(area,wrap="word",state="disabled",bg=BG,fg=TEXT,
            insertbackground=TEXT,relief="flat",borderwidth=0,padx=8,pady=8,
            font=("TkDefaultFont",11),spacing1=3,spacing3=5)
        scroll=ttk.Scrollbar(area,orient="vertical",command=self.chat.yview)
        self.chat.configure(yscrollcommand=scroll.set)
        self.chat.pack(side="left",fill="both",expand=True)
        scroll.pack(side="right",fill="y")
        self.chat.tag_configure("incoming",foreground=TEXT,
            lmargin1=12,lmargin2=12,rmargin=150,spacing1=4,spacing3=4,justify="left")
        self.chat.tag_configure("outgoing",foreground=TEXT,
            lmargin1=150,lmargin2=150,rmargin=12,spacing1=4,spacing3=4,justify="right")
        self.chat.tag_configure("sender",foreground="#c4b5fd",font=("TkDefaultFont",9,"bold"))
        self.chat.tag_configure("time",foreground="#77758b",font=("TkDefaultFont",8))
        self.chat.tag_configure("empty",foreground=MUTED,justify="center")

        compose=tk.Frame(self.root,bg=PANEL,padx=14,pady=12)
        compose.pack(fill="x")
        self.entry=tk.Entry(compose,bg="#25283a",fg=TEXT,insertbackground=TEXT,
            relief="flat",font=("TkDefaultFont",12))
        self.entry.pack(side="left",fill="x",expand=True,ipady=12,padx=(0,8))
        self.entry.bind("<Return>",lambda e:self.send())
        tk.Button(compose,text="Lampirkan",command=self.pick_file,bg="#302b48",
            fg=TEXT,relief="flat",padx=10,pady=9).pack(side="left",padx=4)
        self.face_button=tk.Menubutton(compose,text=":) Emotikon",bg="#302b48",
            fg=TEXT,relief="flat",padx=10,pady=9)
        menu=tk.Menu(self.face_button,tearoff=0,bg="#25283a",fg=TEXT,
            activebackground=PURPLE,activeforeground="white")
        for face in (":)",":D",";)", "<3",":(",":P","B)","o_O","^_^"):
            menu.add_command(label=face,command=lambda value=face:self.add_emoji(value))
        self.face_button.configure(menu=menu)
        self.face_button.pack(side="left",padx=4)
        tk.Button(compose,text="Kirim",command=self.send,bg=PURPLE,fg="white",
            relief="flat",padx=20,pady=10).pack(side="right",padx=(8,0))
        self.show_empty()

    def show_empty(self):
        self.chat.configure(state="normal")
        self.chat.delete("1.0","end")
        self.chat.insert("end","Belum ada pesan. Kirim pesan untuk memulai percakapan.\n","empty")
        self.chat.configure(state="disabled")

    def add_emoji(self,value):
        self.entry.insert("insert",value)
        self.entry.focus_set()

    @staticmethod
    def read_exact(conn,size):
        chunks=[]
        while size:
            chunk=conn.recv(size)
            if not chunk: raise ConnectionError("Koneksi terputus")
            chunks.append(chunk); size-=len(chunk)
        return b"".join(chunks)

    def request(self,payload):
        if not self.host: raise ConnectionError("Server belum ditemukan")
        raw=json.dumps(payload,ensure_ascii=False).encode("utf-8")
        if len(raw)>MAX_FRAME: raise ValueError("Permintaan terlalu besar")
        with socket.create_connection((self.host,CHAT_PORT),timeout=6) as conn:
            conn.settimeout(20)
            conn.sendall(struct.pack(">I",len(raw))+raw)
            size=struct.unpack(">I",self.read_exact(conn,4))[0]
            if not 1<=size<=MAX_FRAME: raise ValueError("Respons server tidak valid")
            return json.loads(self.read_exact(conn,size).decode("utf-8"))

    def discover(self):
        if self.discover_running: return
        self.discover_running=True
        self.status.config(text="Mencari perangkat LAN...")
        def work():
            found=None
            try:
                with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
                    sock.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
                    sock.settimeout(2)
                    sock.sendto(b"DOMCHAT_DISCOVER_V1",("255.255.255.255",DISCOVERY_PORT))
                    data,addr=sock.recvfrom(128)
                    if data==b"DOMCHAT_SERVER_V1": found=addr[0]
            except OSError as exc:
                self.events.put(("status",f"Pencarian gagal: {exc}"))
            self.events.put(("discovered",found))
        threading.Thread(target=work,daemon=True).start()

    def set_host(self,host):
        self.host=host
        self.discover_running=False
        if host:
            self.status.config(text=f"Terhubung • {host}")
            self.refresh()
        else:
            self.status.config(text="Server tidak ditemukan • periksa Wi-Fi")

    def refresh_loop(self):
        if not self.host and not self.discover_running:
            self.discover()
        self.refresh()
        self.root.after(1500,self.refresh_loop)

    def refresh(self):
        if not self.host or self.refresh_running: return
        self.refresh_running=True
        def work():
            try:
                response=self.request({"type":"history"})
                rows=response.get("messages",[])
                if not isinstance(rows,list): raise ValueError("Format riwayat server tidak valid")
                self.events.put(("history",rows))
            except Exception as exc:
                self.events.put(("status",f"Gagal memuat chat: {exc}"))
                if isinstance(exc,(OSError,ConnectionError)):
                    self.events.put(("connection_lost",None))
            finally:
                self.events.put(("refresh_done",None))
        threading.Thread(target=work,daemon=True).start()

    def process_events(self):
        try:
            while True:
                kind,data=self.events.get_nowait()
                if kind=="discovered": self.set_host(data)
                elif kind=="history": self.render(data)
                elif kind=="status": self.status.config(text=data)
                elif kind=="connection_lost":
                    self.host=None
                    self.status.config(text="Koneksi terputus • mencari ulang...")
                elif kind=="refresh_done": self.refresh_running=False
                elif kind=="sent": self.refresh()
                elif kind=="error": messagebox.showerror("DomChat Lite",data)
                elif kind=="info": messagebox.showinfo("DomChat Lite",data)
        except queue.Empty:
            pass
        except Exception as exc:
            self.status.config(text=f"Kesalahan tampilan: {exc}")
        finally:
            self.root.after(100,self.process_events)

    def render(self,rows):
        fresh=[]
        for msg in rows:
            mid=str(msg.get("id") or "")
            if mid and mid not in self.messages_by_id:
                self.messages_by_id[mid]=msg
                fresh.append(msg)
        if not fresh: return
        self.chat.configure(state="normal")
        if len(self.messages_by_id)==len(fresh):
            self.chat.delete("1.0","end")
        for msg in fresh:
            own=msg.get("sender")==self.name
            tag="outgoing" if own else "incoming"
            sender=str(msg.get("sender") or "Unknown")
            self.chat.insert("end",sender+"\n",("sender",tag))
            body=str(msg.get("text") or "")
            if body: self.chat.insert("end",body+"\n",(tag,))
            att=msg.get("attachment")
            if isinstance(att,dict):
                label=f"[FILE] {att.get('filename','lampiran')} ({int(att.get('size',0))//1024} KB)\n"
                start=self.chat.index("end-1c")
                self.chat.insert("end",label,(tag,))
                end=self.chat.index("end-1c")
                self.chat.tag_add("file_"+str(att.get("id")),start,end)
                self.chat.tag_configure("file_"+str(att.get("id")),foreground="#d8c8ff",underline=True)
                self.chat.tag_bind("file_"+str(att.get("id")),"<Button-1>",
                    lambda event,a=att:self.download(a))
            stamp=int(msg.get("timestamp") or 0)
            when=datetime.fromtimestamp(stamp/1000).strftime("%H:%M") if stamp else ""
            self.chat.insert("end",when+"\n\n",("time",tag))
        self.chat.configure(state="disabled")
        self.chat.see("end")
        self.status.config(text=f"Terhubung • {self.host} • {len(self.messages_by_id)} pesan")

    def send(self):
        body=self.entry.get().strip()
        if not body: return
        if not self.host:
            self.status.config(text="Belum terhubung ke server")
            return
        self.entry.delete(0,"end")
        def work():
            try:
                self.request({"type":"message","sender":self.name,"text":body})
                self.events.put(("sent",None))
            except Exception as exc:
                self.events.put(("error",str(exc)))
                if isinstance(exc,(OSError,ConnectionError)):
                    self.events.put(("connection_lost",None))
        threading.Thread(target=work,daemon=True).start()

    def pick_file(self):
        path=filedialog.askopenfilename()
        if not path: return
        def work():
            try:
                p=Path(path); raw=p.read_bytes()
                if not raw or len(raw)>MAX_FILE: raise ValueError("Ukuran file harus 1 byte hingga 12 MB")
                self.request({"type":"upload","sender":self.name,"filename":p.name,
                    "mime":mimetypes.guess_type(p.name)[0] or "application/octet-stream",
                    "data":base64.b64encode(raw).decode("ascii")})
                self.events.put(("sent",None))
            except Exception as exc: self.events.put(("error",str(exc)))
        threading.Thread(target=work,daemon=True).start()

    def download(self,att):
        def work():
            try:
                result=self.request({"type":"download","id":att["id"]})
                name=Path(result["filename"]).name
                target=self.downloads/name
                if target.exists():
                    target=self.downloads/(target.stem+"-"+str(att["id"])[:8]+target.suffix)
                target.write_bytes(base64.b64decode(result["data"]))
                self.events.put(("info",f"File tersimpan: {target}"))
            except Exception as exc: self.events.put(("error",str(exc)))
        threading.Thread(target=work,daemon=True).start()

if __name__=="__main__":
    root=tk.Tk()
    DomChatApp(root)
    root.mainloop()
}