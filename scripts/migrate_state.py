"""Offline, local SQLite migration from EngOmar to DrOmar. No model calls."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

def migrate(home):
    root=Path(home).expanduser().resolve()
    source=root/"plugin-data"/"engomar"/"state.sqlite3"
    dest=root/"plugin-data"/"dromar"/"state.sqlite3"
    if not source.is_file():
        raise ValueError("Legacy database not found: "+str(source))
    if dest.exists() or dest.is_symlink():
        raise ValueError("Destination already exists; refusing to overwrite: "+str(dest))
    if any(p.is_symlink() for p in (source,source.parent,source.parent.parent,dest.parent)):
        raise ValueError("Refusing migration through symbolic links")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("xb"): pass
    try:
        with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)) as old, closing(sqlite3.connect(dest)) as new:
            if old.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
                raise ValueError("Legacy database failed integrity check")
            tables={r[0] for r in old.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"eo_settings","eo_proposals","eo_overrides","sessions"}<=tables:
                raise ValueError("Source does not look like an initialized EngOmar database")
            old.backup(new)
            if new.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
                raise ValueError("Copied database failed integrity check")
            # The copied snapshot includes all tables, including drafts and revisions.
            # Old in-flight authorization must never carry over to a new runtime.
            if "eo_evolve_grants" in tables:
                new.execute("DELETE FROM eo_evolve_grants")
            if "eo_development_runs" in tables:
                new.execute("UPDATE eo_development_runs SET state='interrupted' WHERE state='running'")
            new.execute("UPDATE sessions SET active=0")
            if "eo_session" in tables: new.execute("UPDATE eo_session SET configuring=0")
            new.commit()
    except BaseException:
        dest.unlink(missing_ok=True)
        raise
    return dest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--home",required=True,type=Path,help="Exact Hermes profile home containing plugin-data")
    a=p.parse_args()
    try: dest=migrate(a.home)
    except (ValueError,OSError,sqlite3.Error) as exc: p.exit(1,str(exc)+"\n")
    print("Verified DrOmar database:",dest)
    print("Original EngOmar database retained. Activate DrOmar in a fresh session.")

if __name__=="__main__": main()
