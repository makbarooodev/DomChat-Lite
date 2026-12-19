# Debian XFCE server setup

On the Debian machine, download or clone this repository, then run:

```bash
cd DomChat-Lite/server
sudo bash install.sh
```

The installer creates a restricted system account, installs the Python server under `/opt/domchat-lite`, stores SQLite data under `/var/lib/domchat-lite`, and registers a systemd service.

Useful commands:

```bash
sudo systemctl status domchat-lite
sudo systemctl restart domchat-lite
sudo journalctl -u domchat-lite -f
```

The server listens on UDP 57344 for discovery and TCP 36533 for message submissions. Allow these ports only from trusted local-network devices. This initial prototype does not provide user authentication or transport encryption; do not expose it to the public internet.
