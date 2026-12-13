# Free HTTPS for your homelab with Caddy

Plain `http://` sends your homelab passwords across the network as readable text. This guide puts [Caddy](https://caddyserver.com) in front of your apps as a reverse proxy, lets it run its own small certificate authority, and gets rid of the "Not secure" warning, for free, with no domain and nothing open to the internet.

These are the exact steps from the video, with every command to copy.

▶ **Video walkthrough:** [Free HTTPS for Your Homelab in 3 Steps (Caddy Setup)](https://www.youtube.com/watch?v=7k6Sm8i6g3M) (premieres Dec 14)

![Chrome showing "Connection is secure" for jellyfin.home.arpa, with a certificate from Caddy's own authority](screenshot.png)

**Three steps:** give your apps names → run Caddy with `tls internal` → trust Caddy's root certificate on your devices.

## What you need

- A server running your apps (the video uses [Jellyfin](../self-hosted-netflix-jellyfin/) on port 8096 and [Immich](../self-hosted-google-photos-immich/) on port 2283)
- **Docker** and **Docker Compose** on that server
- Ports **80** and **443** free on the server

The video was filmed with Caddy **2.11** (official `caddy:2` image) on a cloud Linux test machine, not a home server.

## 0. (Optional) See the problem for yourself

On the server, while you sign in to an app over plain http:

```bash
sudo tcpdump -i any -n -A -l 'tcp port 8096' 2>/dev/null | grep -m1 -o '"Pw":"[^"]*"'
```

For Jellyfin this prints the password you just typed. Only capture traffic on networks and servers you own.

## 1. Give your apps names

Certificates are issued for names, so each app needs one. Use **`home.arpa`**, which is set aside for home networks by [RFC 8375](https://www.rfc-editor.org/rfc/rfc8375). Avoid `.local`: it's used by multicast DNS ([RFC 6762](https://www.rfc-editor.org/rfc/rfc6762)).

Find your server's address:

```bash
hostname -I | cut -d' ' -f1
```

**One computer only:** add a line to its hosts file (use your server's address):

```bash
echo '192.168.1.50 jellyfin.home.arpa photos.home.arpa' | sudo tee -a /etc/hosts
```

(Windows: `C:\Windows\System32\drivers\etc\hosts`, edited as administrator.)

**Every device in the house:** add the same names as local DNS records instead: in your router's DNS settings, or in Pi-hole under **Settings → Local DNS Records**. Point every name at the server running Caddy.

## 2. Run Caddy

```bash
mkdir caddy && cd caddy
nano docker-compose.yml
```

[`docker-compose.yml`](docker-compose.yml):

```yaml
services:
  caddy:
    image: caddy:2
    container_name: caddy
    ports:
      - 80:80
      - 443:443
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile
      - ./data:/data
      - ./config:/config
    extra_hosts:
      - host.docker.internal:host-gateway
    restart: unless-stopped
```

- `./data` holds Caddy's certificates **and its root key**. Back it up and keep it private (see [the downsides](#the-honest-downsides)).
- `host.docker.internal` lets Caddy reach apps published on the same machine.

[`Caddyfile`](Caddyfile):

```
jellyfin.home.arpa {
    tls internal
    reverse_proxy host.docker.internal:8096
}

photos.home.arpa {
    tls internal
    reverse_proxy host.docker.internal:2283
}
```

`tls internal` tells Caddy to use its own certificate authority. (For `home.arpa` names Caddy would do this anyway; writing it down makes it obvious.) Add one block per app.

Start it and check the log:

```bash
docker compose up -d
docker compose logs | grep -o 'certificate obtained.*issuer":"[a-z]*'
```

You should see `certificate obtained successfully` for each name, issuer `local`.

If you open `https://jellyfin.home.arpa` now, the browser shows **"Your connection is not private"**. That's expected: nothing trusts Caddy's authority yet. **Don't click "Proceed anyway"**. Do step 3.

### What Caddy made

```bash
docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt .
docker compose cp caddy:/data/caddy/pki/authorities/local/intermediate.crt .
openssl x509 -in root.crt -noout -subject -dates
openssl x509 -in intermediate.crt -noout -subject -dates
echo | openssl s_client -connect jellyfin.home.arpa:443 2>/dev/null | openssl x509 -noout -issuer -dates
```

| Certificate | Lifetime (Caddy's defaults) |
|---|---|
| Root: "Caddy Local Authority" | 10 years |
| Intermediate | 7 days |
| Each site's certificate | 12 hours, renewed automatically |

## 3. Trust Caddy's root on each device

Copy `root.crt` out of the container (above) and install it on every device that should trust your sites. You do this once per device; the root lasts 10 years.

**Linux, Chrome / Chromium (shown in the video):**

```bash
certutil -d sql:$HOME/.pki/nssdb -A -t 'C,,' -n 'Caddy Local CA' -i root.crt
certutil -d sql:$HOME/.pki/nssdb -L
```

(`certutil` is in the `libnss3-tools` package on Debian/Ubuntu.)

**Linux, system-wide** (from [Caddy's docs](https://caddyserver.com/docs/running#local-https-with-docker)):

```bash
docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt /usr/local/share/ca-certificates/root.crt && sudo update-ca-certificates
```

**Mac** (from Caddy's docs):

```bash
docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt /tmp/root.crt && sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain /tmp/root.crt
```

**Windows** (from Caddy's docs, in a terminal run as administrator):

```bat
docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt %TEMP%/root.crt && certutil -addstore -f "ROOT" %TEMP%/root.crt
```

**Firefox** keeps its own list: Settings → Privacy & Security → Certificates → View Certificates → Authorities → Import, select `root.crt`, tick "Trust this CA to identify websites".

**iPhone / iPad:** send `root.crt` to the device (AirDrop or email), install the profile in Settings, then turn on full trust under Settings → General → About → Certificate Trust Settings.

**Android:** Settings → Security → Encryption & credentials → Install a certificate → CA certificate (menu names vary by phone).

(Not filmed: Windows, Mac, Firefox and phones. Menu names change between versions.)

Now open `https://jellyfin.home.arpa` again: no warning. Click the icon left of the address: **Connection is secure**.

## 4. Close the side door (not filmed)

The apps' old `http://server:8096` addresses still work. Once Caddy works, put Caddy and the apps on one Docker network and stop publishing the apps' own ports, so the only way in is through Caddy:

```bash
docker network create proxy
```

Use the files in [`docker-network/`](docker-network/): Caddy joins the `proxy` network and reaches apps by container name (`jellyfin:8096`, `immich_server:2283`).

Then in each app's own `docker-compose.yml`, join the same network and remove the published web port:

```yaml
services:
  jellyfin:
    # ...
    ports:
      - 7359:7359/udp   # keep discovery; remove "- 8096:8096/tcp"
    networks:
      - proxy

networks:
  proxy:
    external: true
```

For Immich, add the network to the `immich-server` service **and keep `default`**, so it can still reach its database:

```yaml
services:
  immich-server:
    # ...
    # remove the "- 2283:2283" port line
    networks:
      - default
      - proxy

networks:
  proxy:
    external: true
```

Run `docker compose up -d` in each folder after editing. (I tested Caddy reaching both apps by container name on a shared network; the edits to the apps' compose files are the standard Docker way to do the same.)

## The other way: a real domain + Let's Encrypt

If you own a domain, Caddy can get free certificates from [Let's Encrypt](https://letsencrypt.org) for names like `jellyfin.yourdomain.com` using the **DNS challenge**: Caddy adds a TXT record at your DNS provider through its API, so nothing at home has to be reachable from the internet, and every device trusts the certificates with nothing to install.

The catches:

- You need a domain and an API token for your DNS provider.
- DNS providers are plugins that aren't in the standard Caddy build: you need a build with [your provider's module](https://github.com/caddy-dns) ([how-to](https://caddy.community/t/how-to-use-dns-provider-modules-in-caddy-2/8148)).
- Public certificates are published in [Certificate Transparency logs](https://letsencrypt.org/docs/faq/), so your hostnames become public, and bots read those logs. A wildcard certificate (`*.yourdomain.com`, which needs the DNS challenge) keeps individual names out.

## The honest downsides

- **Every device needs the root installed**, and some (many TVs and streaming sticks) may not let you add one. Keep those on the old address, or use a real domain.
- **Guard `data/`.** The root key in it can make certificates your devices will trust for *any* website. Back it up, never share it, and never commit it to git.
- HTTPS hides *what* you send, not *which site*: the name (`jellyfin.home.arpa`) is still visible when a connection starts.

## Sources

- Caddy docs: [Automatic HTTPS / Local HTTPS](https://caddyserver.com/docs/automatic-https#local-https), [`tls` directive, internal issuer](https://caddyserver.com/docs/caddyfile/directives/tls#internal), [Running Caddy in Docker](https://caddyserver.com/docs/running#local-https-with-docker)
- [RFC 8375: home.arpa](https://www.rfc-editor.org/rfc/rfc8375) · [RFC 6762: Multicast DNS](https://www.rfc-editor.org/rfc/rfc6762)
- [Let's Encrypt FAQ](https://letsencrypt.org/docs/faq/) · [MDN: Secure contexts](https://developer.mozilla.org/en-US/docs/Web/Security/Secure_Contexts)
