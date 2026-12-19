#!/usr/bin/env python3
import tkinter as tk, threading, websocket
class App:
 def __init__(self,root):
  self.root=root; self.ws=None; root.title("DomChat"); root.geometry("520x600")
  top=tk.Frame(root); top.pack(fill="x",padx=12,pady=12)
  self.host=tk.Entry(top); self.host.insert(0,"ws://127.0.0.1:8765"); self.host.pack(side="left",fill="x",expand=True)
  tk.Button(top,text="Connect",command=self.connect).pack(side="right")
  self.chat=tk.Text(root,state="disabled",wrap="word",relief="flat"); self.chat.pack(fill="both",expand=True,padx=12)
  self.chat.tag_configure("mine",justify="right",spacing3=10); self.chat.tag_configure("peer",justify="left",spacing3=10)
  bottom=tk.Frame(root); bottom.pack(fill="x",padx=12,pady=12)
  self.entry=tk.Entry(bottom); self.entry.pack(side="left",fill="x",expand=True); self.entry.bind("<Return>",lambda e:self.send())
  tk.Button(bottom,text="Kirim",command=self.send).pack(side="right")
 def line(self,value,tag):
  self.chat.config(state="normal"); self.chat.insert("end",value+"\n",tag); self.chat.see("end"); self.chat.config(state="disabled")
 def connect(self):
  def run():
   try:
    self.ws=websocket.create_connection(self.host.get().strip()); self.line("Terhubung","peer")
    while True: self.root.after(0,lambda v=self.ws.recv():self.line("Android: "+v,"peer"))
   except Exception as e:self.root.after(0,lambda:self.line("Koneksi terputus: "+str(e),"peer"))
  threading.Thread(target=run,daemon=True).start()
 def send(self):
  value=self.entry.get().strip()
  if value and self.ws:
   try:self.ws.send(value);self.line(value,"mine");self.entry.delete(0,"end")
   except Exception as e:self.line("Gagal mengirim: "+str(e),"mine")
root=tk.Tk(); App(root); root.mainloop()
