#!/usr/bin/env python3
import asyncio
import websockets

clients = set()

async def handler(ws):
    clients.add(ws)
    try:
        async for message in ws:
            for peer in tuple(clients):
                if peer is not ws:
                    try:
                        await peer.send(message)
                    except websockets.ConnectionClosed:
                        clients.discard(peer)
    finally:
        clients.discard(ws)

async def main():
    async with websockets.serve(handler, "0.0.0.0", 8765):
        print("DomChat server berjalan di port 8765", flush=True)
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
