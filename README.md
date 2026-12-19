# DomChat Lite

LAN-only chat prototype for Android 16 and a Debian XFCE host.

## Components
- Android client: Kotlin + Jetpack Compose
- Server: Python 3 + SQLite
- UDP discovery: 57344
- TCP message transport: 36533
- Framing: 4-byte big-endian length followed by UTF-8 JSON (maximum 64 KiB)

## Run the server
On the Debian computer:
```bash
python3 server/server.py
```

Allow inbound UDP 57344 and TCP 36533 on the local network firewall. Connect the Android device and server to the same Wi-Fi network.

## Build APK
GitHub Actions builds the debug APK on every push to `main`. Open Actions, select the latest successful run, and download the `DomChat-Lite-debug` artifact.
