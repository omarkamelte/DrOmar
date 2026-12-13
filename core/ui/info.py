"""Persistent display preference; independent of execution and accounting."""
import json

def info_enabled(store):
    return store.setting("ui_info",True) is not False

def info_command(store,raw):
    action=" ".join(raw.casefold().split())
    if action not in {"info","infoon","infooff","info on","info off"}:return None
    if action!="info":
        enabled=action in {"infoon","info on"}
        with store.db() as db:
            db.execute("INSERT INTO eo_settings VALUES ('ui_info',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(json.dumps(enabled),))
    enabled=info_enabled(store)
    return "DrOmar info: "+("ON — plan and summary visible." if enabled else "OFF — plan and summary hidden.")+" Usage and feedback still recorded."
