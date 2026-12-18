# Add to your vetting logic
def min_required_ev(odds, hours_to_kickoff):
    odds = float(odds)
    if odds < 1.70: return 100  # Auto-reject
    base = 2.0 if odds < 2.20 else 4.0 if odds < 2.80 else 6.5
    
    # Late kickoff penalty
    if hours_to_kickoff < 2: base += 3.0
    elif hours_to_kickoff < 6: base += 1.5
    return base
