# Homelab starter stack: 5 apps to run first

Five free, self-hosted apps that everything else in a homelab sits on, in **one folder** and **one Docker Compose file**:

| App | What it does for you |
|---|---|
| [Caddy](https://caddyserver.com) | HTTPS and proper names (`https://vault.home.arpa`) for every app |
| [Pi-hole](https://pi-hole.net) | DNS for the whole house: your own local names, plus ad and tracker blocking |
| [Uptime Kuma](https://github.com/louislam/uptime-kuma) | Checks your apps every 20 seconds and tells you when one goes down |
| [Vaultwarden](https://github.com/dani-garcia/vaultwarden) | Your own password manager, using the free Bitwarden apps |
| [Homepage](https://gethomepage.dev) | One page with every app, and live numbers from Pi-hole and Uptime Kuma |

These are the exact files from the video.

▶ **Video walkthrough:** [5 Apps Every Homelab Should Run First](https://www.youtube.com/watch?v=nwxy2SVsAkU) (premieres Dec 16)

![Homepage showing Pi-hole, Uptime Kuma, Vaultwarden and Caddy with live stats](screenshot.png)

## What you need

- A Linux server (an old PC or mini PC is fine) with **Docker** and **Docker Compose**
- Ports **53**, **80** and **443** free on the server
- Ten minutes

The video was filmed on a cloud Linux test machine, not a home server, with the official images listed in `docker-compose.yml`.

> **Ubuntu / Debian note:** `systemd-resolved` often already listens on port 53, and Pi-hole won't start. See Pi-hole's [Docker notes](https://github.com/pi-hole/docker-pi-hole#installing-on-ubuntu-or-fedora) for the fix.

## 1. One folder, one compose file

```bash
mkdir stack && cd stack
nano docker-compose.yml
```

Paste [`docker-compose.yml`](docker-compose.yml). **Change `FTLCONF_webserver_api_password`** to your own Pi-hole admin password. Each app keeps its data in a folder next to this file (`./pihole`, `./vaultwarden`, ...). That matters in step 7.

## 2. The Caddyfile

```bash
nano Caddyfile
```

Paste [`Caddyfile`](Caddyfile). One block per app: the name, `tls internal` (HTTPS from Caddy's own certificate authority) and where to send the traffic. Caddy reaches the other apps by their container names, because Compose puts them all on one network.

To get rid of the browser warning, trust Caddy's root certificate on each device. That's step 3 of the [HTTPS with Caddy guide](../homelab-https-caddy/).

## 3. Homepage's config

```bash
mkdir homepage
```

Copy the four files from [`homepage/`](homepage/) into it. In `services.yaml`, put your Pi-hole password in the Pi-hole widget's `key`. The Uptime Kuma widget reads a status page with the slug `homelab` (you make it in step 5).

## 4. Start it

```bash
docker compose up -d
docker compose ps
```

All five should say `Up`.

## 5. Pi-hole: names for every device, and no ads

1. Point your names at the server. Until Pi-hole is set up, add them to one computer's hosts file (use your server's address from `hostname -I`):
   ```bash
   echo '192.168.1.50 home.home.arpa pihole.home.arpa status.home.arpa vault.home.arpa' | sudo tee -a /etc/hosts
   ```
2. Open `https://pihole.home.arpa/admin` and sign in with your password.
3. **Settings → Local DNS Records**: add `home.home.arpa`, `pihole.home.arpa`, `status.home.arpa` and `vault.home.arpa`, each pointing at the server's address.
4. Check it from any computer:
   ```bash
   dig +short vault.home.arpa @192.168.1.50     # your server's address
   dig +short doubleclick.net @192.168.1.50     # 0.0.0.0 = blocked
   ```
5. In your router's DHCP settings, set the DNS server to the Pi-hole's address, so every device uses it.

Out of the box Pi-hole loads [StevenBlack's hosts list](https://github.com/StevenBlack/hosts), about 90,000 ad and tracker names. **Before you switch your router over, note its current DNS setting**, so you can switch back if the server is ever down.

## 6. Uptime Kuma: know when something breaks

1. Open `https://status.home.arpa`. Version 2 asks where to keep its data: choose **SQLite**. Then create an admin account.
2. **Add New Monitor**: type HTTP(s), a name, the app's address, and **Heartbeat Interval 20** (the default is 60; 20 is the minimum in version 2).
3. Do the same for each app. Inside the stack you can use container names, e.g. `http://vaultwarden`, `http://pihole/admin/`, `http://homepage:3000`.
4. **Status Pages → New Status Page**, slug `homelab`, and add your monitors. Homepage's widget reads it.
5. **Settings → Notifications** to send alerts to Discord, Telegram, email, ntfy and many more.

Test it: `docker stop` one of your apps and watch it go **Down**, then `docker start` it.

## 7. Vaultwarden: your passwords, then close sign-ups

1. Open `https://vault.home.arpa` → **Create account**. Your master password is the one password you'll need to remember. Vaultwarden can't recover it.
2. Use the free Bitwarden browser extension and phone apps: in their settings, choose **self-hosted** and enter `https://vault.home.arpa` (each device must trust Caddy's root certificate).
3. **Once your accounts exist, turn sign-ups off.** By default anyone who can reach Vaultwarden can register. Add one line under `vaultwarden:` → `environment:`:
   ```yaml
         SIGNUPS_ALLOWED: "false"
   ```
   ```bash
   docker compose up -d vaultwarden
   ```
   Existing accounts still sign in. (An organization owner or admin can still invite people. See the [Vaultwarden wiki](https://github.com/dani-garcia/vaultwarden/wiki/Disable-registration-of-new-users).)

## 8. Homepage

Open `https://home.home.arpa`. Every app, one click away, with Pi-hole's numbers and Uptime Kuma's status. Edit the YAML files in `homepage/` to add your own apps. It reloads on save. `HOMEPAGE_ALLOWED_HOSTS` in the compose file must list the name you open it by.

## 9. Back up one folder

The whole stack is the `stack` folder: the compose file, the Caddyfile, and every app's data. Back it up, and `docker compose up -d` on a new machine brings everything back.

```bash
sudo du -sh *
```

The [automatic backup script](../homelab-backup-script/) works on this folder as it is. Stop the stack first (`docker compose stop`) or back up at a quiet time, so the databases are consistent.

## The honest downsides

- **One machine.** If the server dies, Uptime Kuma dies with it and can't tell you. Watch the server itself from a second device.
- **Pi-hole is your DNS.** If it's down, your house can't look up names. Know how to switch your router back.
- **Vaultwarden holds your passwords.** Back it up, keep it on your home network or behind a VPN, and keep the image updated (`docker compose pull && docker compose up -d`). Don't open it to the internet unless you know what you're doing.
- **Caddy's own certificate authority** needs its root trusted on every device. Some TVs can't. See the [HTTPS guide](../homelab-https-caddy/) for the alternative with a real domain.

## Not shown in the video

The test machine has no direct DNS to the internet, so Pi-hole forwarding everyday lookups isn't shown, and the blocklist download went through that machine's proxy. A home server needs none of that.

Not affiliated with any of these projects or with Bitwarden.
