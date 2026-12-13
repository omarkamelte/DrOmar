# Migrate EngOmar to DrOmar v0.9.0

This is a plugin identity change, not a routine update. The repository is now `omarkamelte/DrOmar`; the manifest, tool names, slash command, delegation backend, skill namespace and principal name use DrOmar/dromar. Stable agent IDs, database schema, revision IDs and project keys remain unchanged. Historical user text is not rewritten.

## Existing installations (Windows PowerShell)

1. Finish or cancel all active Hermes work. Exit every Hermes session. If the gateway is running, stop it using `hermes gateway stop --all` and confirm only when safe.
2. Run `hermes plugins disable engomar`. Do **not** update or uninstall the old plugin before migration.
3. Clone the renamed repository in a new directory and run the offline migration script using the actual Hermes profile home. Example for the previously observed Windows installation:

```powershell
git clone https://github.com/omarkamelte/DrOmar.git
python .\DrOmar\scripts\migrate_state.py --home "$env:LOCALAPPDATA\hermes"
```

If using a named profile or HERMES_HOME override, use its actual home instead. Verify the source is the existing `plugin-data/engomar/state.sqlite3`. The script refuses missing/invalid input or an existing destination; it uses SQLite backup and integrity checks, leaves the original intact, and resets copied activation and stale evolution grants. It does not copy credentials or alter Hermes settings. Do not run it while the old plugin is writing. An interrupted in-memory mission cannot be resumed.

4. After successful copy:

```powershell
hermes plugins install omarkamelte/DrOmar
hermes plugins enable dromar
hermes config set delegation.backend dromar
hermes plugins doctor dromar
```

Review the new plugin's capability consent. If you previously customized Hermes toolsets, backend-specific settings or the engomar_evolution auxiliary task, review/reapply those settings under the new ID. Do not enable both plugins. Restart the gateway only if you used it previously, and open a fresh Hermes session.

5. Run `Ask DrOmar`, `Config DrOmar`, `show agents`, `done`, `Evolve-Plan DrOmar`. Verify old pins, proposals and learned capabilities before deleting anything. Test a small Reader delegation. The migration does not consume model tokens; the optional delegation test does.

## Rollback
Close DrOmar sessions, stop the gateway, disable dromar, enable engomar, set delegation.backend back to engomar and restart. The old DB is the original snapshot; new changes made after migration are not automatically merged back. Never overwrite either database. Keep the disabled legacy install until you have verified DrOmar. Fresh installs without legacy state need no migration.

For subsequent updates use `hermes plugins update dromar`. Old natural-language product commands remain aliases, not a second installation.
