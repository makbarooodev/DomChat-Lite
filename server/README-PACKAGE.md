# DomChat Lite Debian package

The GitHub Actions workflow builds `domchat-lite-server.deb` automatically.

## Install

Download the `DomChat-Lite-server-deb` artifact from a successful GitHub Actions run, then install it on Debian XFCE:

```bash
sudo apt install ./domchat-lite-server.deb
```

The package installs the server at `/usr/lib/domchat-lite/server.py`, creates the restricted `domchat` system account, stores the SQLite database in `/var/lib/domchat-lite`, and registers the systemd service.

## Service

```bash
sudo systemctl status domchat-lite
sudo journalctl -u domchat-lite -f
```

Allow inbound UDP 57344 and TCP 36533 only from trusted devices on the local Wi-Fi network.

The current prototype does not yet provide authentication or transport encryption. Do not expose these ports to the public internet.
