"""One Claude session at a time on the overnight work.

A session holds the lock for a number of minutes and renews it while it works. A lock that has
expired is free, so a session stopped by a usage limit never blocks the next one for long.

Usage (any Python 3):
  lock.py check                  prints "free" (exit 0) or "busy ..." (exit 1)
  lock.py hold MINUTES NOTE...   takes or renews the lock until now + MINUTES
  lock.py release                frees it
  lock.py show                   prints the current lock
"""
import datetime
import json
import pathlib
import sys

PATH = pathlib.Path("/Users/shero/halite/.prep/overnight/LOCK")
NOW = datetime.datetime.now(datetime.timezone.utc)


def read():
    try:
        return json.loads(PATH.read_text())
    except (OSError, ValueError):
        return None


def main(argv):
    command = argv[1] if len(argv) > 1 else "show"
    if command == "check":
        lock = read()
        if lock and datetime.datetime.fromisoformat(lock["expires_at"]) > NOW:
            print(f"busy: held by {lock.get('note', '?')} until {lock['expires_at']}")
            return 1
        print("free")
        return 0
    if command == "hold":
        minutes = int(argv[2])
        note = " ".join(argv[3:]) or "session"
        PATH.parent.mkdir(parents=True, exist_ok=True)
        expires = NOW + datetime.timedelta(minutes=minutes)
        PATH.write_text(json.dumps({"expires_at": expires.isoformat(), "note": note, "set_at": NOW.isoformat()}))
        print(f"held by {note} until {expires.isoformat()}")
        return 0
    if command == "release":
        PATH.unlink(missing_ok=True)
        print("released")
        return 0
    print(PATH.read_text() if PATH.exists() else "no lock")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
