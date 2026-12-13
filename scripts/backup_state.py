"""Explicit local SQLite backup; refuses to overwrite an existing destination."""
import argparse
import sqlite3
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path); p.add_argument("destination",type=Path)
    a=p.parse_args(); source=a.source.resolve(); dest=a.destination.resolve()
    if not source.is_file() or source==dest or dest.exists(): p.error("Source must exist; destination must be new")
    if not dest.parent.is_dir(): p.error("Destination directory must exist")
    with dest.open("xb"): pass
    try:
        with sqlite3.connect(source.as_uri()+"?mode=ro",uri=True) as db, sqlite3.connect(dest) as backup:
            db.backup(backup)
    except Exception:
        dest.unlink(missing_ok=True); raise
    print("Local backup created:",dest)
if __name__=="__main__": main()
