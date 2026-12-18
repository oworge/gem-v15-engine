src = open("app.py", "r", encoding="utf-8").read()

marker = "# === _gem_safe_gate_v4: SCHEMA-AWARE UPCOMING & 68%-100% FILTER ==="
if marker in src:
    src = src.split(marker)[0]

v5_gate = '''
# === _gem_safe_gate_v4: SCHEMA-AWARE UPCOMING & 68%-100% FILTER ===
from datetime import datetime as _dt, timezone as _tz
import json as _json, math as _math
from flask import request as _req

def _valid_fixture_v5(row):
    now_utc = _dt.now(_tz.utc)
    today_str = now_utc.strftime("%Y-%m-%d")
    now_hm = now_utc.strftime("%H:%M")

    # 1. Check exact kickoff fields from your live schema: ko_display, fixture_date + ko
    ko_disp = str(row.get("ko_display") or "").strip()
    f_date  = str(row.get("fixture_date") or row.get("feed_date") or "").strip()
    ko_hm   = str(row.get("ko") or "").strip()

    if len(ko_disp) >= 16:
        if ko_disp[:10] < today_str:
            return False
        if ko_disp[:10] == today_str and ko_disp[11:16] <= now_hm:
            return False
    elif f_date:
        if f_date[:10] < today_str:
            return False
        if f_date[:10] == today_str and len(ko_hm) >= 5 and ko_hm[:5] <= now_hm:
            return False

    # 2. Enforce 68%-100% on primary prob AND ensemble.blended_prob
    try:
        p_main = float(row.get("prob", 0))
        if p_main > 1.0:
            p_main /= 100.0
    except (TypeError, ValueError):
        p_main = 0.0
    if not (0.68 <= p_main <= 1.00):
        return False

    ens = row.get("ensemble")
    if isinstance(ens, dict) and ens.get("blended_prob") is not None:
        try:
            b_prob = float(ens["blended_prob"])
            if b_prob > 1.0:
                b_prob /= 100.0
            if not (0.68 <= b_prob <= 1.00):
                return False
        except (TypeError, ValueError):
            pass

    return True

def _clean_node_v5(node):
    if isinstance(node, list):
        cleaned = []
        for item in node:
            if isinstance(item, dict) and any(k in item for k in ("fixture", "match", "ko_display", "market")):
                if _valid_fixture_v5(item):
                    cleaned.append(_clean_node_v5(item))
            else:
                cleaned.append(_clean_node_v5(item))
        return cleaned
    if isinstance(node, dict):
        out = {}
        for k, v in node.items():
            if k in ("clv_audit", "bets"):
                out[k] = v
            else:
                out[k] = _clean_node_v5(v)
        # Recompute total_odds if this dict is an accumulator slip with legs
        for legs_key in ("legs", "picks", "selections"):
            if isinstance(out.get(legs_key), list) and "total_odds" in out:
                odds_prod = 1.0
                for lg in out[legs_key]:
                    try:
                        odds_prod *= float(lg.get("odds", 1.0))
                    except (TypeError, ValueError):
                        pass
                out["total_odds"] = round(odds_prod, 2)
        return out
    return node

@app.after_request
def _gem_safe_after_request_v5(response):
    path = _req.path or ""
    if any(skip in path for skip in ("audit", "settle", "clv", "health", "backup", "performance")):
        return response
    if "application/json" in (response.content_type or ""):
        try:
            data = _json.loads(response.get_data(as_text=True))
            data = _clean_node_v5(data)
            response.set_data(_json.dumps(data))
        except Exception:
            pass
    return response
'''

src = src.rstrip() + "\n" + v5_gate
open("app.py", "w", encoding="utf-8").write(src)
print("[OK] Installed recursive v5 filter (ko_display > now & 68%-100% prob)")
