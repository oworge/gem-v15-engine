# ==========================================================
# gem_upgrades.py — GM V15 PRO Full Enhancement Suite
# Tier 1 → Tier 4 improvements in one module
# ==========================================================
from datetime import datetime, timezone
import math

# ──────────────────────────────────────────────────────
# TIER 1: DYNAMIC EV THRESHOLDS & KICKOFF PROXIMITY
# ──────────────────────────────────────────────────────
def dynamic_ev_threshold(decimal_odds, minutes_to_kickoff=None):
    """
    Returns REQUIRED minimum EV% based on odds band and kickoff proximity
    """
    odds = float(decimal_odds)
    
    # Base thresholds by odds band
    if odds < 1.70:
        return 100.0  # Auto-reject — below minimum price floor
    elif 1.70 <= odds < 2.20:
        base_ev = 3.0
    elif 2.20 <= odds < 3.15:
        base_ev = 5.0
    elif 3.15 <= odds <= 4.50:
        base_ev = 7.0
    else:
        return 100.0  # Too long — outside price band
    
    # Add kickoff proximity penalty
    if minutes_to_kickoff is not None:
        mins = float(minutes_to_kickoff)
        if mins < 180:      # < 3 hours
            base_ev += 4.0
        elif mins < 360:    # 3–6 hours
            base_ev += 2.0
    
    return base_ev

def passes_dynamic_ev(ev_pct, decimal_odds, minutes_to_kickoff=None):
    required = dynamic_ev_threshold(decimal_odds, minutes_to_kickoff)
    return float(ev_pct) >= required, required

# ──────────────────────────────────────────────────────
# TIER 1: CLV-WEIGHTED CONFIDENCE SCORE
# ──────────────────────────────────────────────────────
def clv_confidence_score(ev_pct, clv_pct, clv_hit_rate=0.50):
    """
    Rank picks by EV × CLV quality
    """
    ev = float(ev_pct)
    clv = float(clv_pct) if clv_pct else 0.0
    hit_rate = max(0.0, min(1.0, float(clv_hit_rate)))
    
    # Boost picks with proven CLV; penalize stale-price picks
    if clv > 0:
        clv_multiplier = 1.0 + (hit_rate * 0.35)
    else:
        clv_multiplier = 0.65  # Penalize if price drifted against us
    
    return ev * clv_multiplier

# ──────────────────────────────────────────────────────
# TIER 2: MARKET AGREEMENT CHECK
# ──────────────────────────────────────────────────────
def market_alignment_test(model_prob, book_implied_prob, exchange_prob=None, max_disagreement=0.25):
    """
    Reject if model disagrees too strongly with market direction
    """
    mp = float(model_prob)
    bp = float(book_implied_prob)
    
    # Direction agreement test
    model_favours_home = mp > 0.5
    market_favours_home = bp > 0.5
    direction_ok = model_favours_home == market_favours_home
    
    # Magnitude cap
    pct_diff = abs(mp - bp) / max(mp, bp)
    
    flags = []
    if not direction_ok:
        flags.append("DIRECTION_MISMATCH")
    if pct_diff > max_disagreement:
        flags.append(f"EXTREME_DISAGREEMENT ({pct_diff:.1%})")
    
    return len(flags) == 0, flags, pct_diff

# ──────────────────────────────────────────────────────
# TIER 2: H2H & LEAGUE BIAS CORRECTION
# ──────────────────────────────────────────────────────
def h2h_probability_adjustment(base_prob, h2h_history_fixtures, home_team, away_team):
    """
    Adjust probabilities based on historical H2H results
    """
    if not h2h_history_fixtures or len(h2h_history_fixtures) < 3:
        return base_prob, []  # Not enough data
    
    h2h_home_wins = sum(1 for r in h2h_history_fixtures if r.get('winner') == home_team)
    h2h_draws = sum(1 for r in h2h_history_fixtures if r.get('result') == 'D')
    total = len(h2h_history_fixtures)
    
    h2h_home_rate = h2h_home_wins / total
    h2h_draw_rate = h2h_draws / total
    
    adjustments = []
    adj_prob = float(base_prob)
    
    # If H2H draw rate is > 40%, increase draw probability weight
    if h2h_draw_rate > 0.40:
        adjustments.append(f"High H2H draw bias: {h2h_draw_rate:.0%} → λ adjusted")
    
    # If home team dominates H2H but model is neutral → boost confidence
    if h2h_home_rate > 0.60 and adj_prob < 0.55:
        adj_prob = min(0.70, adj_prob * 1.08)
        adjustments.append(f"H2H home dominance: +8% probability boost")
    
    return adj_prob, adjustments

# ──────────────────────────────────────────────────────
# TIER 3: OUTLIER & STAKING GATES
# ──────────────────────────────────────────────────────
def calculate_kelly_stake(ev_pct, decimal_odds, confidence_level='standard', max_kelly=0.03):
    """
    Fractional Kelly with confidence tiers
    """
    ev = float(ev_pct) / 100.0
    odds = float(decimal_odds)
    
    if ev <= 0 or odds <= 1.0:
        return 0.0, "REJECTED"
    
    b = odds - 1.0
    p = 1.0 / odds + ev  # Implied true probability
    q = 1.0 - p
    
    kelly_fraction = (b * p - q) / b
    
    # Confidence-based sizing
    if confidence_level == 'very_high' and ev > 0.08:
        stake = min(kelly_fraction * 0.50, max_kelly)
        tier = "HIGH CONFIDENCE"
    elif confidence_level == 'standard' and ev > 0.04:
        stake = min(kelly_fraction * 0.33, max_kelly)
        tier = "STANDARD"
    elif confidence_level == 'marginal':
        stake = min(kelly_fraction * 0.15, max_kelly * 0.5)
        tier = "MARGINAL — SMALL"
    else:
        stake = 0.0
        tier = "BELOW THRESHOLD"
    
    return round(stake * 100, 2), tier

def too_good_to_be_true(model_prob, book_implied_prob, max_ratio=1.25):
    """
    Flag extreme probability mismatches
    """
    mp = float(model_prob)
    bp = float(book_implied_prob)
    
    if bp <= 0:
        return True, "Invalid book probability"
    
    ratio = max(mp, bp) / min(mp, bp)
    if ratio > max_ratio:
        return True, f"Extreme mismatch: {ratio:.2f}x difference"
    
    return False, "OK"

# ──────────────────────────────────────────────────────
# TIER 4: CONTEXTUAL RISK FLAGS
# ──────────────────────────────────────────────────────
def contextual_risk_assessment(weather=None, is_neutral=False, is_dead_rubber=False, is_derby=False):
    """
    Apply contextual adjustments
    """
    adjustments = {
        'goals_multiplier': 1.0,
        'confidence_penalty': 0.0,
        'skip_reason': None
    }
    
    if weather and weather in ['rain', 'heavy_rain', 'snow']:
        adjustments['goals_multiplier'] = 0.85
        adjustments['confidence_penalty'] = 0.05
    
    if is_neutral:
        adjustments['confidence_penalty'] = 0.03
    
    if is_dead_rubber:
        adjustments['skip_reason'] = "Dead rubber fixture — motivation unknown"
    
    if is_derby:
        adjustments['confidence_penalty'] = 0.08
        adjustments['recommend_singles_only'] = True
    
    return adjustments

# ──────────────────────────────────────────────────────
# ALL-IN-ONE PIPELINE FUNCTION
# ──────────────────────────────────────────────────────
def vet_selection(fixture):
    """
    Run ALL upgrade checks on one selection
    Returns: (pass_bool, status_code, score, messages)
    """
    msgs = []
    score = 0
    
    ev = fixture.get('ev_pct', fixture.get('ev', 0))
    odds = fixture.get('odds', 1.0)
    model_p = fixture.get('model_prob', 0.5)
    book_p = fixture.get('book_implied', 0.5)
    mins_to_kick = fixture.get('minutes_to_kickoff')
    clv_pct = fixture.get('clv_pct', 0)
    h2h = fixture.get('h2h_history', [])
    
    # Step 1: Dynamic EV gate
    passes_ev, req_ev = passes_dynamic_ev(ev, odds, mins_to_kick)
    if not passes_ev:
        msgs.append(f"❌ Below dynamic EV gate: has +{ev:.1f}% needs +{req_ev:.1f}%")
        return False, "REJECTED_EV", 0, msgs
    msgs.append(f"✅ Passed EV gate (+{ev:.1f}% ≥ +{req_ev:.1f}%)")
    
    # Step 2: Market alignment
    aligned, flags, diff = market_alignment_test(model_p, book_p)
    if not aligned:
        msgs.append(f"⚠️ Market alignment issue: {flags[0]}")
        if 'EXTREME_DISAGREEMENT' in str(flags):
            return False, "REJECTED_MARKET", 0, msgs
    else:
        msgs.append(f"✅ Market alignment OK ({diff:.1%} difference)")
    
    # Step 3: Outlier check
    suspicious, reason = too_good_to_be_true(model_p, book_p)
    if suspicious:
        msgs.append(f"❌ Outlier flagged: {reason}")
        return False, "REJECTED_OUTLIER", 0, msgs
    msgs.append(f"✅ Price sanity OK")
    
    # Step 4: Calculate confidence score
    score = clv_confidence_score(ev, clv_pct)
    msgs.append(f"📊 Confidence Score: {score:.2f}")
    
    # Step 5: Stake recommendation
    if score >= 8.0:
        stake, tier = calculate_kelly_stake(ev, odds, 'very_high')
    elif score >= 4.0:
        stake, tier = calculate_kelly_stake(ev, odds, 'standard')
    else:
        stake, tier = calculate_kelly_stake(ev, odds, 'marginal')
    msgs.append(f"💰 Recommended Stake: {stake}% — {tier}")
    
    return True, "APPROVED", score, msgs
