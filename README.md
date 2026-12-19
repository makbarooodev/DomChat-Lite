# DomChat

DomChat menghubungkan Android dan Debian melalui jaringan Wi-Fi lokal.

## Debian
1. Install paket `domchat.deb`.
2. Jalankan server: `domchat-server`.
3. Cari alamat IP lokal Debian dengan `hostname -I`.
4. Buka aplikasi DomChat desktop, lalu hubungkan ke `ws://127.0.0.1:8765`.

## Android
1. Install APK.
2. Masukkan `ws://IP-DEBIAN:8765` (ganti dengan IP Debian).
3. Tekan Hubungkan.

Port server: TCP 8765. Kedua perangkat harus berada di Wi-Fi yang sama.
