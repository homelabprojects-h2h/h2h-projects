# Self-hosted Netflix with Jellyfin

[Jellyfin](https://jellyfin.org) is a free, open-source media server. It turns the films on your own disk into a streaming service, with posters, descriptions, a web player, and apps for TVs and phones. There's no account to make and no paid tier.

These are the exact steps from the video, with every command to copy.

▶ **Video walkthrough:** [I Built My Own Netflix for $0 (Jellyfin Setup)](https://www.youtube.com/watch?v=BuJU5nF3g6E) (premieres Dec 13)

![The Movies library in Jellyfin: nine open and public-domain films, with posters found automatically](screenshot.png)

> **Only use media you own or have the rights to.** The films in the video are Blender Foundation open movies and public-domain classics (see [CREDITS.md](CREDITS.md)).

## What you need

- A computer that stays on: an old PC, a mini PC or a NAS
- Linux with **Docker** and **Docker Compose** ([install guide](https://docs.docker.com/engine/install/)). Jellyfin also has [installers](https://jellyfin.org/downloads/) for Windows, macOS and Linux if you'd rather skip Docker.
- Your films in one folder

The video was filmed with Jellyfin **12.4.0** (official `jellyfin/jellyfin` image) on a cloud Linux test machine with 4 CPU cores and no GPU.

## 1. Organize your films

One folder per film, named with the title and the year in brackets. This is how Jellyfin finds the right poster and description.

```
~/media/movies/
├── Big Buck Bunny (2008)/
│   └── Big Buck Bunny (2008).webm
├── Sintel (2010)/
│   └── Sintel (2010).webm
└── Tears of Steel (2012)/
    └── Tears of Steel (2012).webm
```

See Jellyfin's [movie naming guide](https://jellyfin.org/docs/general/server/media/movies) for more.

## 2. Write the compose file

```bash
mkdir jellyfin && cd jellyfin
```

```bash
nano docker-compose.yml
```

Paste this, and change `/home/you/media` to your own media folder:

```yaml
services:
  jellyfin:
    image: jellyfin/jellyfin
    container_name: jellyfin
    ports:
      - 8096:8096/tcp
      - 7359:7359/udp
    volumes:
      - ./config:/config
      - ./cache:/cache
      - type: bind
        source: /home/you/media
        target: /media
        read_only: true
    restart: unless-stopped
```

Save with `Ctrl+O`, `Enter`, and exit with `Ctrl+X`.

- **8096** is the web page.
- **7359/udp** lets apps on your home network find the server by themselves.
- `config` and `cache` are Jellyfin's own data, next to the compose file.
- Your media is mounted **read only**, so Jellyfin can't change or delete your films.

This is a trimmed version of the compose file in Jellyfin's [container docs](https://jellyfin.org/docs/general/installation/container).

> In the video there's also a `docker-compose.override.yml`. It's only there because the test machine reaches the internet through a proxy. **A home server doesn't need it.**

## 3. Start it

```bash
docker compose up -d
```

```bash
docker compose ps
```

Wait until the status says `healthy` (about 10 to 15 seconds in the video, with the image already downloaded).

## 4. Run the setup wizard

Open `http://<your-server-ip>:8096` in a browser.

1. Give the server a name, and pick your language.
2. Create your admin user and password.
3. **Add Media Library**: content type **Movies**, folder **/media/movies** (the folder you mounted). Set the metadata language and country. The Movie Database is ticked by default as a source for descriptions and posters. Click **OK**.
4. Pick the server's language, and leave **Allow remote connections** as it is for now (see step 8).
5. **Finish**, and sign in.

Jellyfin scans the folder and fills in posters and descriptions by itself. In the video it took 17 seconds for nine films.

## 5. Play a film, and check Playback Info

Open a film and press play. In the player, click the **settings** (gear) icon, then **Playback Info**:

- **Direct playing**: your device can play the file as it is, and the server just sends it. Almost no CPU.
- **Transcoding**: the server converts the video live, because the device can't play the format or the connection is too slow for the bitrate. This is heavy on the CPU.

To test transcoding yourself: settings, **Quality**, choose **1.5 Mbps**.

## 6. Measure it

```bash
docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}'
```

What the video measured on a 4-core cloud Xeon with no GPU (average of three readings, one stream):

| | CPU (100% = one core) |
|---|---|
| Direct play | 1.2% |
| Transcoding a 1080p VP9 film to 1.5 Mbps H.264 | 320% |
| Idle | 0.01%, about 440 MiB of RAM |

Jellyfin transcodes ahead as fast as it can (4.6× to 10.8× real time in these tests), so it uses every core it can get while it does. Your numbers will differ.

## 7. Hardware acceleration (optional)

Dashboard → **Playback** → **Transcoding** → **Hardware acceleration**. Options include Intel Quick Sync (QSV), Nvidia NVENC, AMD AMF, VA-API, Apple VideoToolbox, Rockchip MPP and V4L2.

With Docker you also need to pass the GPU into the container. Follow Jellyfin's [hardware acceleration guide](https://jellyfin.org/docs/general/post-install/transcoding/hardware-acceleration/) for your hardware. For Intel, the docs prefer QSV on mainstream chips.

If your devices can direct play your files, you may not need this at all.

## 8. Apps and watching away from home

Official apps: Android, iPhone/iPad, Android TV and Fire TV, Roku, LG and Samsung TVs, Xbox, and Jellyfin Media Player for desktop. See the [clients list](https://jellyfin.org/downloads/clients).

Away from home, **don't forward port 8096 to the whole internet.** Easier and safer options:

- A private VPN such as [Tailscale](https://tailscale.com) or [WireGuard](https://www.wireguard.com)
- A reverse proxy with HTTPS (more work: see Jellyfin's [networking docs](https://jellyfin.org/docs/general/post-install/networking/))

## 9. Look after it

- **Back up** the `config` folder (users, libraries, watch history). Your films need their own backup.
- **Update** with:

```bash
docker compose pull && docker compose up -d
```

Read the [release notes](https://github.com/jellyfin/jellyfin/releases) before big updates.

## Stop or remove it

```bash
docker compose down
```

Your films are never touched. Delete the `jellyfin` folder to remove Jellyfin's own data too.
