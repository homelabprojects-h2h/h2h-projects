# Self-hosted Google Photos with Immich

[Immich](https://immich.app) is a free, open-source photo and video app you run on your own server. It looks a lot like Google Photos: a timeline, smart search where the AI runs on your own machine, a map, face recognition, albums and sharing, plus phone apps that back up new photos automatically.

These are the exact steps from the video, with every command to copy.

▶ **Video walkthrough:** [I Replaced Google Photos With My Homelab (Immich Setup)](https://www.youtube.com/watch?v=5foZJOtYDMc) (premieres Dec 11)

![A photo's Info panel in Immich: date, camera, place and a small map](screenshot.png)

## What you need

- A Linux machine with **Docker** and **Docker Compose** ([install guide](https://docs.docker.com/engine/install/))
- **RAM:** 6 GB minimum, 8 GB recommended. With 4 GB, run Immich with machine learning turned off.
- **CPU:** 2 cores minimum, 4 recommended
- **Storage:** a big drive (or NAS share) for the photos, and a **local SSD** for the database. The database should never be on a network share.

These come from Immich's [requirements page](https://docs.immich.app/install/requirements). Check it for the latest.

The video was filmed with Immich **v3.4.2** on a cloud Linux test machine with 4 CPU cores and no GPU.

## 1. Download the two files

```bash
mkdir immich-app && cd immich-app
```

```bash
wget -O docker-compose.yml https://github.com/immich-app/immich/releases/latest/download/docker-compose.yml
```

```bash
wget -O .env https://github.com/immich-app/immich/releases/latest/download/example.env
```

```bash
ls -a
```

The compose file runs four containers: `immich-server` (web page and API, on port **2283**), `immich-machine-learning` (smart search and faces), a Postgres database, and Valkey (a Redis-compatible cache).

## 2. Edit the settings

```bash
nano .env
```

| Setting | What to set |
|---|---|
| `UPLOAD_LOCATION` | Where your photos are stored. Point it at your big drive, e.g. `/mnt/photos/immich` |
| `DB_DATA_LOCATION` | Where the database goes. Keep it on a local SSD |
| `TZ` | Uncomment it and set your time zone, e.g. `America/New_York` ([list](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones)) |
| `IMMICH_VERSION` | `v3` follows the latest 3.x. Pin an exact version like `v3.4.2` if you only want to update when you choose |
| `DB_PASSWORD` | Change it to your own random password, **letters and numbers only** (A-Z, a-z, 0-9) |

To make a random password:

```bash
openssl rand -hex 16
```

Save with **Ctrl+O**, then **Enter**, and exit with **Ctrl+X**.

> **Only if machine learning won't start:** on a machine with IPv6 turned off, the machine learning container can fail with `Address family not supported by protocol` (Errno 97). Adding this line to `.env` fixed it on the test machine. Most setups don't need it.
>
> ```
> IMMICH_HOST=0.0.0.0
> ```

## 3. Start it

```bash
docker compose up -d
```

The first start downloads the images, about 4.7 GB in total, so give it a while. Check on it with:

```bash
docker compose ps
```

When all four containers say `(healthy)`, it's ready. On the test machine that took about 30 seconds once the images were downloaded.

## 4. Create the admin account

Open `http://<your-server-ip>:2283` in a browser (on the server itself, `http://localhost:2283`).

1. Click **Getting Started**. The first account you create becomes the **admin**, who manages users and settings.
2. Log in, and go through the short setup: theme, language, server privacy, user privacy, storage template, backups and the mobile app.
3. On **Server Privacy**: the map uses Immich's tile service (`tiles.immich.cloud`) and the version check contacts `version.immich.cloud`. Both are optional and can be turned off later in settings.

## 5. Upload photos

- **Web:** click **Upload** at the top right and pick your photos.
- **Phone:** install the Immich app ([iOS](https://apps.apple.com/app/immich/id1613945652), [Android](https://play.google.com/store/apps/details?id=app.alextran.immich)), enter your server's address, log in, and turn on backup.

After an upload, Immich makes thumbnails, reads each photo's details, and runs the AI models in the background. You can watch this under **Administration › Job Queues**. On the test machine, 75 photos took about 25 seconds. A large library will take hours the first time.

> The machine learning models are downloaded once, from Hugging Face, the first time they're needed. After that, smart search and face recognition run on your server.

## 6. Try it

- **Smart search:** type plain English into the search bar, like `dog on the beach` or `snowy mountains`. Results are ranked by how well they match, so the best matches come first.
- **Photo details:** open a photo and click **Info** (the ⓘ button) for date, camera, place and a small map.
- **Map:** the **Map** page shows every photo that has a location.
- **People:** faces are grouped automatically under **Explore**. Name someone to search by their name.

## 7. Check what it uses

```bash
docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}'
```

```bash
du -sh library
```

On the test machine, right after uploading 75 photos: server 1.56 GiB of RAM, Postgres 546 MiB, machine learning 323 MiB, Valkey about 6 MiB. The `library` folder was 74 MB for about 46 MB of originals; the rest is thumbnails and previews. Your numbers will differ, and a bigger library uses more.

## 8. Back up your photos (not just the database)

Immich backs up its **database** by itself: **Administration › Settings › Database Dump Settings**. By default it runs every night at 2 AM and keeps 14. The dumps go into `UPLOAD_LOCATION/backups`.

That's only the database: albums, faces, people and settings. **Your photos are not in it.** Back up the whole `UPLOAD_LOCATION` folder too, and follow the 3-2-1 rule: **3** copies, on **2** different devices, with **1** somewhere else.

Example: copy the photo folder to a NAS that's mounted at `/mnt/nas`. The files are created by the containers as root, so use `sudo`.

```bash
sudo rsync -a ~/immich-app/library/ /mnt/nas/immich-backup/
```

To run it every night at 4 AM, after the 2 AM database dump:

```bash
sudo crontab -e
```

```
0 4 * * * rsync -a /home/you/immich-app/library/ /mnt/nas/immich-backup/
```

Change `/home/you` to your own home folder. For encrypted backups that only store what changed, look at [restic](https://restic.net) or [Borg](https://www.borgbackup.org). The [homelab backup script](../homelab-backup-script/) from the previous video is great for config folders like `immich-app` itself (your `.env` and compose file).

Then **test a restore**. Immich's [backup and restore guide](https://docs.immich.app/administration/backup-and-restore) has the steps. The welcome page of a fresh install also has a **Restore From Backup** button.

## 9. Reaching it away from home

Don't open port 2283 to the whole internet. A common, safer option is a private VPN such as [Tailscale](https://tailscale.com) or [WireGuard](https://www.wireguard.com), so your phone reaches the server as if it were at home.

## 10. Updating

Read the [release notes](https://github.com/immich-app/immich/releases) first, because some updates need a manual step. Then:

```bash
cd ~/immich-app
```

```bash
docker compose pull && docker compose up -d
```

## Honest downsides

- **You're the IT department:** updates, backups and keeping the server running are on you.
- **If the server is off, your photos are offline** until it's back.
- Google's editing and sharing tools are more polished.

A gentle way to start: keep Google Photos, point the Immich phone app at your server as well, and use both for a month before you delete anything.

## About the demo photos

The 75 photos in the video are free images from Unsplash, used under the Unsplash License. See [CREDITS.md](CREDITS.md) for every photographer, and how the demo's locations and dates were set.

Immich is an independent open-source project (AGPL-3.0). This guide isn't affiliated with Immich, FUTO or Google.
