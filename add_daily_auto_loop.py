from pathlib import Path

p1 = Path("part1_backend.py")
src = p1.read_text(encoding="utf-8")

daily_loop_code = """

import threading as _threading
import time as _time
from zoneinfo import ZoneInfo as _ZoneInfo

_DAILY_SCHED_STARTED = False
_LAST_DAILY_RUN_SLOT = ""

def _daily_london_loop():
    global _LAST_DAILY_RUN_SLOT
    tz = _ZoneInfo("Europe/London")
    while True:
        try:
            now_uk = datetime.now(tz)
            slot = now_uk.strftime("%Y-%m-%d %H:%M")
            hm = now_uk.strftime("%H:%M")
            if hm in ("00:00", "07:00") and slot != _LAST_DAILY_RUN_SLOT:
                _LAST_DAILY_RUN_SLOT = slot
                if "refresh_global_slate" in globals():
                    refresh_global_slate(4)
                if "run_espn_auto_settle_and_elo" in globals() and hm == "07:00":
                    try:
                        run_espn_auto_settle_and_elo(2)
                    except Exception:
                        pass
        except Exception:
            pass
        _time.sleep(25)

def start_daily_london_scheduler():
    global _DAILY_SCHED_STARTED
    if _DAILY_SCHED_STARTED:
        return
    _DAILY_SCHED_STARTED = True
    t = _threading.Thread(target=_daily_london_loop, daemon=True, name="gem-daily-uk-scheduler")
    t.start()

start_daily_london_scheduler()
"""

if "start_daily_london_scheduler()" not in src:
    p1.write_text(src + daily_loop_code, encoding="utf-8")
    print("DAILY_LONDON_SCHEDULER_ADDED")
