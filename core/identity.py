"""Canonical plugin identity and explicit migration guard."""
PLUGIN_ID = "dromar"
LEGACY_ID = "engomar"

def state_path(data_dir):
    target=data_dir(PLUGIN_ID)/"state.sqlite3"
    # Never silently create an empty new database beside an existing legacy one.
    legacy=target.parent.parent/LEGACY_ID/"state.sqlite3"
    if not target.exists() and legacy.is_file():
        raise RuntimeError("DrOmar migration required: stop Hermes and run scripts/migrate_state.py --home HERMES_HOME before activation.")
    return target
