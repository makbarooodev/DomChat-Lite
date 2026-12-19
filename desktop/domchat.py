#!/usr/bin/env python3
"""DomChat Lite desktop client."""
import base64, json, mimetypes, os, queue, socket, struct, threading, tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from datetime import datetime

DISCOVERY_PORT=57344
CHAT_PORT=36533
MAX_FRAME=18*1024*1024
BG="#10111a"; PANEL="#191b29"; TEXT="#f5f4ff"; MUTED="#9b9bb3"
PURPLE="#8b5cf6"; INCOMING="#242638"; OUTGOING="#5636a6"

class DomChatApp:
    def __init__(self,root):
        self.root=root
        self.root.title("DomChat Lite")
        self.root.geometry("940x680")
        self.root.minsize(680,480)
        self.root.configure(bg=BG)
        self.host=None
        self.name=socket.gethostname()
        self.last_ids=set()
        self.events=queue.Queue()
        self.refresh_lock=threading.Lock()
        self.refresh_running=False
        self.downloads=Path.home()/"Downloads"/"DomChat Lite"
        self.downloads.mkdir(parents=True,exist_ok=True)
        self.build_ui()
        self.root.after(400,self.discover)
        self.root.after(1800,self.refresh_loop)
        self.root.after(100,self.process_events)

    def build_ui(self):
        top=tk.Frame(self.root,bg=PANEL,padx=22,pady=15)
        top.pack(fill="x")
        tk.Label(top,text="DC",bg=PANEL,fg=PURPLE,font=("TkDefaultFont",28,"bold")).pack(side="left",padx=(0,10))
        tk.Label(top,text="DomChat Lite",bg=PANEL,fg=TEXT,font=("TkDefaultFont",19,"bold")).pack(side="left")
        self.status=tk.Label(top,text="Mencari perangkat LAN…",bg=PANEL,fg=MUTED)
        self.status.pack(side="left",padx=18)
        tk.Button(top,text="Cari perangkat",command=self.discover,bg="#29263d",fg=TEXT,relief="flat",padx=12,pady=7).pack(side="right")
        wrap=tk.Frame(self.root,bg=BG,padx=18,pady=14)
        wrap.pack(fill="both",expand=True)
        self.canvas=tk.Canvas(wrap,bg=BG,highlightthickness=0)
        scroll=ttk.Scrollbar(wrap,orient="vertical",command=self.canvas.yview)
        self.messages=tk.Frame(self.canvas,bg=BG)
        self.messages.bind("<Configure>",lambda e:self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.messages_window=self.canvas.create_window((0,0),window=self.messages,anchor="nw")
        self.canvas.bind("<Configure>",lambda event:self.canvas.itemconfigure(self.messages_window,width=event.width))
        self.canvas.configure(yscrollcommand=scroll.set)
        self.empty_label=tk.Label(self.messages,text="Belum ada pesan. Kirim pesan dari Android atau mulai percakapan di sini.",bg=BG,fg=MUTED,font=("TkDefaultFont",11))
        self.empty_label.pack(pady=28)
        self.canvas.pack(side="left",fill="both",expand=True)
        scroll.pack(side="right",fill="y")
        compose=tk.Frame(self.root,bg=PANEL,padx=14,pady=12)
        compose.pack(fill="x")
        self.entry=tk.Entry(compose,bg="#25283a",fg=TEXT,insertbackground=TEXT,relief="flat",font=("TkDefaultFont",12))
        self.entry.pack(side="left",fill="x",expand=True,ipady=12,padx=(0,8))
        self.entry.bind("<Return>",lambda e:self.send())
        tk.Button(compose,text="Lampirkan",command=self.pick_file,bg="#302b48",fg=TEXT,relief="flat",padx=10,pady=9).pack(side="left",padx=4)
        self.face_button=tk.Menubutton(compose,text=":) Emotikon",bg="#302b48",fg=TEXT,relief="flat",padx=10,pady=9)
        self.face_menu=tk.Menu(self.face_button,tearoff=0,bg="#25283a",fg=TEXT,activebackground=PURPLE,activeforeground="white")
        for face in (":)",":D",";)","<3",":(",":P","B)","o_O","^_^"):
            self.face_menu.add_command(label=face,command=lambda value=face:self.add_emoji(value))
        self.face_button.configure(menu=self.face_menu)
        self.face_button.pack(side="left",padx=4)
        tk.Button(compose,text="Kirim",command=self.send,bg=PURPLE,fg="white",relief="flat",padx=20,pady=10).pack(side="right",padx=(8,0))

    def add_emoji(self,value=":)"):
        self.entry.insert("insert",value)
        self.entry.focus_set()

    def request(self,payload):
        if not self.host:
            raise ConnectionError("Server belum ditemukan")
        raw=json.dumps(payload,ensure_ascii=False).encode("utf-8")
        if len(raw)>MAX_FRAME:
            raise ValueError("Permintaan terlalu besar")
        with socket.create_connection((self.host,CHAT_PORT),timeout=8) as conn:
            conn.settimeout(20)
            conn.sendall(struct.pack(">I",len(raw))+raw)
            size=struct.unpack(">I",self.read_exact(conn,4))[0]
            if not 1<=size<=MAX_FRAME:
                raise ValueError("Respons server tidak valid")
            return json.loads(self.read_exact(conn,size).decode("utf-8"))

    @staticmethod
    def read_exact(conn,size):
        parts=[]
        while size:
            part=conn.recv(size)
            if not part:
                raise ConnectionError("Koneksi terputus")
            parts.append(part)
            size-=len(part)
        return b"".join(parts)

    def discover(self):
        self.status.config(text="Mencari perangkat LAN…")
        def work():
            found=None
            try:
                with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
                    s.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
                    s.settimeout(1.5)
                    s.sendto(b"DOMCHAT_DISCOVER_V1",("255.255.255.255",DISCOVERY_PORT))
                    data,addr=s.recvfrom(128)
                    if data==b"DOMCHAT_SERVER_V1":
                        found=addr[0]
            except OSError:
                pass
            self.events.put(("discovered",found))
        threading.Thread(target=work,daemon=True).start()

    def set_host(self,host):
        self.host=host
        self.status.config(text=f"Terhubung • {host}" if host else "Server tidak ditemukan • periksa Wi-Fi")
        if host:
            self.refresh()

    def refresh_loop(self):
        self.refresh()
        self.root.after(1800,self.refresh_loop)

    def refresh(self):
        if not self.host or self.refresh_running:
            return
        self.refresh_running=True
        def work():
            try:
                rows=self.request({"type":"history"}).get("messages",[])
                self.events.put(("history",rows))
            except Exception as exc:
                self.events.put(("error",str(exc)))
            finally:
                self.events.put(("refresh_done",None))
        threading.Thread(target=work,daemon=True).start()

    def process_events(self):
        try:
            while True:
                kind,data=self.events.get_nowait()
                if kind=="discovered":
                    self.set_host(data)
                elif kind=="history":
                    self.render(data)
                    if self.host:
                        self.status.config(text=f"Terhubung • {self.host} • sinkron")
                elif kind=="error":
                    self.status.config(text=f"Koneksi bermasalah: {data}")
                elif kind=="refresh_done":
                    self.refresh_running=False
                elif kind=="sent":
                    self.refresh()
                elif kind=="dialog_error":
                    messagebox.showerror("DomChat Lite",data)
                elif kind=="dialog_info":
                    messagebox.showinfo("File tersimpan",data)
        except queue.Empty:
            pass
        self.root.after(100,self.process_events)

    def render(self,rows):
        if rows and self.empty_label.winfo_manager():
            self.empty_label.pack_forget()
        elif not rows and not self.empty_label.winfo_manager():
            self.empty_label.pack(pady=28)
        for msg in rows:
            mid=msg.get("id")
            if not mid or mid in self.last_ids:
                continue
            self.last_ids.add(mid)
            own=msg.get("sender")==self.name
            outer=tk.Frame(self.messages,bg=BG)
            outer.pack(fill="x",pady=5,padx=4)
            side="right" if own else "left"
            bubble=tk.Frame(outer,bg=OUTGOING if own else INCOMING,padx=13,pady=9)
            bubble.pack(side=side,anchor=side)
            tk.Label(bubble,text=msg.get("sender","Unknown"),bg=bubble["bg"],fg="#c4b5fd" if own else "#a5b4fc",font=("TkDefaultFont",9,"bold")).pack(anchor="w")
            if msg.get("text"):
                tk.Label(bubble,text=msg["text"],bg=bubble["bg"],fg=TEXT,wraplength=520,justify="left",font=("TkDefaultFont",11)).pack(anchor="w",pady=(3,2))
            att=msg.get("attachment")
            if att:
                label=f"📎 {att['filename']} • {att['size']//1024} KB"
                tk.Button(bubble,text=label,command=lambda a=att:self.download(a),bg="#37314e",fg=TEXT,relief="flat",anchor="w").pack(anchor="w",pady=4)
            stamp=datetime.fromtimestamp(msg.get("timestamp",0)/1000).strftime("%H:%M")
            tk.Label(bubble,text=stamp,bg=bubble["bg"],fg=MUTED,font=("TkDefaultFont",8)).pack(anchor="e")
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(1)

    def send(self):
        body=self.entry.get().strip()
        if not body:
            return
        self.entry.delete(0,"end")
        def work():
            try:
                self.request({"type":"message","sender":self.name,"text":body})
                self.events.put(("sent",None))
            except Exception as exc:
                self.events.put(("dialog_error",str(exc)))
        threading.Thread(target=work,daemon=True).start()

    def pick_file(self):
        path=filedialog.askopenfilename()
        if not path:
            return
        def work():
            try:
                p=Path(path)
                raw=p.read_bytes()
                if len(raw)>12*1024*1024:
                    raise ValueError("Ukuran maksimal file 12 MB")
                self.request({"type":"upload","sender":self.name,"filename":p.name,
                    "mime":mimetypes.guess_type(p.name)[0] or "application/octet-stream",
                    "data":base64.b64encode(raw).decode("ascii")})
                self.events.put(("sent",None))
            except Exception as exc:
                self.events.put(("dialog_error",str(exc)))
        threading.Thread(target=work,daemon=True).start()

    def download(self,att):
        def work():
            try:
                result=self.request({"type":"download","id":att["id"]})
                safe=Path(result["filename"]).name
                target=self.downloads/safe
                if target.exists():
                    target=self.downloads/(target.stem+"-"+att["id"][:8]+target.suffix)
                target.write_bytes(base64.b64decode(result["data"]))
                self.events.put(("dialog_info",str(target)))
            except Exception as exc:
                self.events.put(("dialog_error",str(exc)))
        threading.Thread(target=work,daemon=True).start()

if __name__=="__main__":
    root=tk.Tk()
    DomChatApp(root)
    root.mainloop()
