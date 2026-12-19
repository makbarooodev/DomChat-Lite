# DomChat

Local Wi-Fi messenger for Android and Debian.

Debian server: install python3-websockets, then run python3 server/server.py.
Find Debian IP with hostname -I. Server listens on port 8765.
Android: install APK, enter ws://DEBIAN-LAN-IP:8765 and connect.
Both devices must use the same Wi-Fi network.
