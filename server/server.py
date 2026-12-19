#!/usr/bin/env python3
import asyncio
import websockets
clients=set()
async def handler(ws):
 clients.add(ws)
 try:
  async for message in ws:
   for client in tuple(clients):
    if client is not ws: await client.send(message)
 finally: clients.discard(ws)
async def main():
 print("DomChat WebSocket aktif pada port 8765",flush=True)
 async with websockets.serve(handler,"0.0.0.0",8765): await asyncio.Future()
if __name__=="__main__": asyncio.run(main())
