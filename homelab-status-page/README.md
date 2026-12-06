# Homelab status page in Python

A live status page for your homelab in one Python file, about 70 lines and nothing to install. Every 10 seconds it checks your services. It shows each one as UP or DOWN, with how fast it answered and its uptime.

▶ **Video walkthrough:** [Build a Homelab Status Page in Python](https://www.youtube.com/watch?v=vHXMGmGBt_o) (premieres Dec 9)

![Status page with one service down](screenshot.png)

## What you need

- A Linux machine on your network: a VM, a Raspberry Pi, an old laptop
- Python 3 (most Linux systems already have it; tested on Python 3.13)
- About 15 minutes

## 1. Check Python is installed

```bash
python3 --version
```

If you see `command not found` on Debian or Ubuntu, install it:

```bash
sudo apt install python3
```

## 2. Make a project folder

```bash
mkdir ~/status-page && cd ~/status-page
```

## 3. Get the script

Option A: download it.

```bash
curl -O https://raw.githubusercontent.com/homelabprojects-h2h/h2h-projects/main/homelab-status-page/status.py
```

Option B: open an editor and paste in [`status.py`](status.py).

```bash
nano status.py
```

Paste the code, then save with **Ctrl+O** and **Enter**, and exit with **Ctrl+X**.

## 4. Add your own services

The only part you need to edit is `SERVICES` near the top. Each line is a name and an address:

```python
SERVICES = [
    ("Media server",   "http://192.168.1.20:8096"),
    ("Home Assistant", "http://192.168.1.21:8123"),
    ("NAS (SSH)",      "192.168.1.30:22"),
]
```

- **`http://...`** loads the address like a web page. Use this for anything with a web interface.
- **`host:port`** only checks that something accepts a connection on that port. Use this for SSH, databases, game servers and other things that don't serve web pages.

Keep the quotes and the comma at the end of each line.

## 5. Run it

```bash
python3 status.py
```

It prints `Status page running on http://localhost:8080`. Open it in a browser:

- on the same machine: `http://localhost:8080`
- from any other device on your network: `http://<server-ip>:8080` (find the IP with `hostname -I`)

The page refreshes itself every 5 seconds. Stop the script with **Ctrl+C**.

## 6. Run it at boot (systemd)

Running it in a terminal means it stops when you close the terminal. To keep it running all the time and start it at boot:

1. Download [`status-page.service`](status-page.service) and change `you` to your username (run `whoami`) in all three places.
2. Install and start it:

```bash
sudo cp status-page.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now status-page
```

Check it's running:

```bash
systemctl status status-page
```

If it ever crashes, systemd restarts it after 5 seconds. After you edit `status.py`, restart it to load the changes:

```bash
sudo systemctl restart status-page
```

## Troubleshooting

| Problem | Fix |
|---|---|
| `OSError: [Errno 98] Address already in use` | Something else is using port 8080. Change `8080` on the last line of `status.py` to another number, such as `8090`. |
| Page works on the server but not from your laptop | A firewall is probably blocking it. On Ubuntu with ufw: `sudo ufw allow 8080/tcp` |
| A service shows DOWN but it's running | Open its address in a browser on the server to check the address and port. Pages that answer with an error (such as 401 "login required" or 404) count as DOWN, so check a page that loads without logging in, or use a `host:port` check instead. |
| Uptime went back to 100% | Uptime is counted from when the script started, and it resets when the script restarts. |

## Keep it private

- The page has **no password** and shows what's running on your network. Keep it on your home network.
- **Don't** port-forward 8080 on your router.
- To check it while you're away, use a VPN such as WireGuard or Tailscale.

## Ideas to add next

- Phone alerts when something goes down (for example with [ntfy](https://ntfy.sh))
- Save the history to a file so uptime survives a restart
- Show free disk space
- Ping your router, printer and switches

## How the video was recorded

The demo ran on a Linux test machine, and its three "services" were stand-ins: small Python servers on the usual ports, so they could be stopped on purpose. That machine doesn't run systemd, so step 6 isn't shown live. The service file was checked with `systemd-analyze verify`.
