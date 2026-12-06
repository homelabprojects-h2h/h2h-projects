# backup.py - back up your homelab folders to dated .tar.gz files. Standard library only.
import tarfile, time
from pathlib import Path

# 1. What to back up, where the backups go, and how many to keep
SOURCES = [
    "/home/you/homeassistant",
    "/home/you/docker",
]
DEST = Path("/home/you/backups")
KEEP = 7

# 2. Make one backup file with every folder inside
def make_backup():
    DEST.mkdir(parents=True, exist_ok=True)
    name = DEST / time.strftime("backup-%Y-%m-%d_%H-%M-%S.tar.gz")
    with tarfile.open(name, "w:gz") as tar:
        for folder in SOURCES:
            if Path(folder).exists():
                tar.add(folder, arcname=Path(folder).name)
            else:
                print("Skipping (not found):", folder)
    return name

# 3. Delete the oldest backups, keep the newest KEEP
def clean_up():
    backups = sorted(DEST.glob("backup-*.tar.gz"))
    for old in backups[:-KEEP]:
        old.unlink()
        print("Deleted old backup:", old.name)

# 4. Run it
backup = make_backup()
size_kb = backup.stat().st_size // 1000
print(f"Saved {backup.name} ({size_kb:,} KB)")
clean_up()
