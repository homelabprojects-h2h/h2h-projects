# Automatic homelab backups in Python

A backup script for your homelab in about 35 lines of Python, with nothing to install. It packs the folders you choose into one dated, compressed `.tar.gz` file, keeps the newest 7 and deletes older ones. With one cron line, it runs by itself every night.

▶ **Video walkthrough:** [Automatic Homelab Backups With Python](https://www.youtube.com/watch?v=Ev0knVq7Ju8) (premieres Dec 10)

![Deleting a file, then restoring it from the backup](screenshot.png)

## What you need

- A Linux machine with Python 3 (most Linux systems already have it; tested on Python 3.13)
- The folders you want to protect, such as your Home Assistant config or Docker compose files
- Ideally, a second drive or a NAS share to keep the backups on (see [step 9](#9-keep-a-copy-somewhere-else))
- About 15 minutes

## 1. Check Python is installed

```bash
python3 --version
```

If you see `command not found` on Debian or Ubuntu, install it:

```bash
sudo apt install python3
```

## 2. Get the script

Option A: download it.

```bash
cd ~
curl -O https://raw.githubusercontent.com/homelabprojects-h2h/h2h-projects/main/homelab-backup-script/backup.py
```

Option B: open an editor and paste in [`backup.py`](backup.py).

```bash
cd ~
nano backup.py
```

Paste the code, then save with **Ctrl+O** and **Enter**, and exit with **Ctrl+X**.

## 3. Choose what to back up

The only part you need to edit is part 1 near the top:

```python
SOURCES = [
    "/home/you/homeassistant",
    "/home/you/docker",
]
DEST = Path("/home/you/backups")
KEEP = 7
```

- **`SOURCES`**: the folders to back up, one per line, in quotes, with a comma at the end.
- **`DEST`**: where the backup files go. The folder is created if it doesn't exist.
- **`KEEP`**: how many backups to keep. With one backup a night, 7 is one week.

Change `you` to your username (run `whoami`). Use full paths starting with `/`, not `~`.

## 4. Run it

```bash
python3 backup.py
```

You'll see something like:

```
Saved backup-2026-12-06_14-30-01.tar.gz (612 KB)
```

If a folder in `SOURCES` doesn't exist, the script prints `Skipping (not found):` and carries on.

To see what's inside a backup without unpacking it:

```bash
tar -tzf ~/backups/backup-2026-12-06_14-30-01.tar.gz
```

## 5. Test the clean-up

To check the clean-up without waiting a week, set `KEEP = 3`, run the script four or five times, and list the folder:

```bash
ls ~/backups
```

Only the newest three are left, and each run prints `Deleted old backup:` for the ones it removed. Set `KEEP` back to `7` when you're done.

The script deletes only files in `DEST` whose names start with `backup-` and end with `.tar.gz`.

## 6. Restore one file

Pick the newest backup:

```bash
ls ~/backups
```

Inside the backup, each folder is stored under its own name (for example `homeassistant/automations.yaml`). Restore a file into the folder that **contains** the backed-up folder. For `/home/you/homeassistant`, that's your home folder:

```bash
cd ~
tar -xzf backups/backup-2026-12-06_14-30-01.tar.gz homeassistant/automations.yaml
```

The file goes back where it was, with the same contents and date.

> **Careful:** extracting overwrites files that already exist. If you're not sure, use step 7 instead.

## 7. Restore everything into a separate folder

```bash
mkdir ~/restore
tar -xzf ~/backups/backup-2026-12-06_14-30-01.tar.gz -C ~/restore
ls ~/restore
```

Look around, and copy back only what you need. This is also how you'd move your setup to a new machine.

## 8. Run it every night with cron

```bash
crontab -e
```

The first time, it may ask you to pick an editor: choose `nano`. Add this line at the bottom (change `you` to your username):

```
0 3 * * * /usr/bin/python3 /home/you/backup.py >> /home/you/backup.log 2>&1
```

The five fields are minute, hour, day of the month, month and day of the week, and `*` means every. `0 3 * * *` means every day at 3:00 AM. The part after `>>` saves the script's output and any errors to `backup.log`.

Save and exit, then check the job is there:

```bash
crontab -l
```

To watch it work, you can use `* * * * *` (every minute) at first, as in the video. Once a backup shows up in `~/backups` and `backup.log`, change it back to `0 3 * * *`.

Check where Python is on your machine with `which python3` and use that path.

## 9. Keep a copy somewhere else

A backup on the same disk isn't really a backup: if that drive dies, you lose both. A common rule of thumb is **3-2-1**: three copies of your data, on two kinds of storage, with one somewhere else.

- **Easiest:** point `DEST` at another drive or a NAS share mounted on your server, for example `DEST = Path("/mnt/nas/backups")`.
- **Or copy to another machine** with `rsync` over SSH. First set up an SSH key so it can log in without a password:

  ```bash
  ssh-keygen -t ed25519
  ssh-copy-id you@192.168.1.30
  ```

  Then add a second cron line that runs half an hour after the backup (change the user, IP and folder; the folder must already exist on the other machine):

  ```
  30 3 * * * rsync -a /home/you/backups/ you@192.168.1.30:/srv/backups/
  ```

  `rsync` copies only new files. It doesn't delete old backups on the other machine, so clean that folder up now and then.

## Troubleshooting

| Problem | Fix |
|---|---|
| `PermissionError: [Errno 13] Permission denied` | Some files belong to root, which is common with Docker volumes. Run it with `sudo python3 backup.py`, and add the cron job with `sudo crontab -e` instead. |
| Cron doesn't seem to run it | Use full paths for Python, the script and the log in the cron line, and check `backup.log`. Cron doesn't use your terminal's settings, so `~` and short names may not work. |
| `Skipping (not found):` | Check the path in `SOURCES` with `ls`. Paths are case-sensitive. |
| A restored database is damaged or won't open | A database copied while the app is writing to it may not restore cleanly. Stop the container before the backup runs, or also use the app's own backups, such as Home Assistant's built-in backups. |
| The backup disk fills up | Lower `KEEP`, or leave out large folders you can download again, such as media or Docker images. |

## Why not restic or Borg?

For bigger setups, [restic](https://restic.net) and [BorgBackup](https://www.borgbackup.org) are excellent, free and open-source tools with encryption and deduplication, so repeat backups take very little space. This script is for config folders: one file you can read in a minute, and backups that open with plain `tar` on any Linux machine.

## Ideas to add next

- Phone alerts when a backup fails (for example with [ntfy](https://ntfy.sh))
- Skip files you don't need, such as logs, with the `filter` argument of `tar.add`
- Pair it with the [homelab status page](../homelab-status-page/)

## How the video was recorded

The demo ran on a Linux test machine. Its Home Assistant and Docker folders were samples made for the recording, so files could be deleted on purpose. The cron job in the video used `* * * * *` (every minute) so it could be shown firing; for real use, use `0 3 * * *`. The rsync example was tested between two folders on one machine, not over the network.
