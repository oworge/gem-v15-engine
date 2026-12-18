from pathlib import Path

p2 = Path("part2_ui.py")
src = p2.read_text(encoding="utf-8")

# Restore DB from GCS when part2_ui loads
restore_hook = (
    "try:\n"
    "    from gcs_ledger_sync import restore_ledger_from_gcs, backup_ledger_to_gcs\n"
    "    restore_ledger_from_gcs()\n"
    "except Exception:\n"
    "    def backup_ledger_to_gcs():\n"
    "        return False\n"
)
if "restore_ledger_from_gcs()" not in src:
    src = restore_hook + "\n" + src

# Backup DB to GCS inside gem_cron()
old_cron_ret = '        out["auto_settled"] = settled_now\n        return jsonify(out), 200'
new_cron_ret = (
    '        out["auto_settled"] = settled_now\n'
    '        try:\n'
    '            out["gcs_backed_up"] = bool(backup_ledger_to_gcs())\n'
    '        except Exception:\n'
    '            out["gcs_backed_up"] = False\n'
    '        return jsonify(out), 200'
)
if old_cron_ret in src and 'out["gcs_backed_up"]' not in src:
    src = src.replace(old_cron_ret, new_cron_ret, 1)

# Backup DB to GCS inside /api/settle-match if present
target_settle = 'return jsonify({"ok": True'
if target_settle in src and 'backup_ledger_to_gcs()' not in src.split(target_settle)[1][:300]:
    src = src.replace(target_settle, 'try:\n            backup_ledger_to_gcs()\n        except Exception:\n            pass\n        ' + target_settle, 1)

p2.write_text(src, encoding="utf-8")
print("GCS_PERSISTENCE_WIRED")
