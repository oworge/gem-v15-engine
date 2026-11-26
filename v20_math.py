import math

def _cal(p, t=1.12):
    p = min(0.96, max(0.04, p))
    a, b = p ** (1.0 / t), (1.0 - p) ** (1.0 / t)
    return a / (a + b)

def dc_grid(lh, la, rho=-0.11, mg=8):
    g, tot = [[0.0]*mg for _ in range(mg)], 0.0
    for i in range(mg):
        pi = (math.exp(-lh)*(lh**i))/math.factorial(i)
        for j in range(mg):
            pj = (math.exp(-la)*(la**j))/math.factorial(j)
            tau = (1-lh*la*rho) if (i==0 and j==0) else ((1+lh*rho) if (i==0 and j==1) else ((1+la*rho) if (i==1 and j==0) else ((1-rho) if (i==1 and j==1) else 1.0)))
            p = max(0.0, pi*pj*tau); g[i][j] = p; tot += p
    tot = max(1e-6, tot)
    return [[g[i][j]/tot for j in range(mg)] for i in range(mg)]

def full_markets(lh, la, rho=-0.11):
    ft = dc_grid(lh, la, rho, 8)
    g1 = dc_grid(lh*0.44, la*0.44, rho-0.02, 5)
    g2 = dc_grid(lh*0.56, la*0.56, rho+0.02, 6)
    ph = pd = pa = po15 = po25 = po35 = pb = pb_o25 = pwtn_h = pwtn_a = pah_h1 = pah_a1 = 0.0
    bsc, bp = (1, 1), -1.0
    for i in range(8):
        for j in range(8):
            p = ft[i][j]
            if i > j: ph += p
            elif i == j: pd += p
            else: pa += p
            if i + j >= 2: po15 += p
            if i + j >= 3: po25 += p
            if i + j >= 4: po35 += p
            if i >= 1 and j >= 1:
                pb += p
                if i + j >= 3: pb_o25 += p
            if i >= 1 and j == 0: pwtn_h += p
            if j >= 1 and i == 0: pwtn_a += p
            if (i - j) >= 2: pah_h1 += p
            if (j - i) >= 2: pah_a1 += p
            if p > bp: bp, bsc = p, (i, j)
    ph, pd, pa = _cal(ph), _cal(pd, 1.05), _cal(pa)
    s3 = ph + pd + pa
    ph, pd, pa = ph/s3, pd/s3, pa/s3
    htft = {}
    for i1 in range(5):
        for j1 in range(5):
            s1 = "1" if i1 > j1 else ("X" if i1 == j1 else "2")
            for i2 in range(6):
                for j2 in range(6):
                    s2 = "1" if (i1+i2) > (j1+j2) else ("X" if (i1+i2) == (j1+j2) else "2")
                    htft[f"{s1}/{s2}"] = htft.get(f"{s1}/{s2}", 0.0) + g1[i1][j1]*g2[i2][j2]
    return {
        "p_home": ph, "p_draw": pd, "p_away": pa, "p_1x": ph + pd, "p_x2": pa + pd,
        "p_dnb_h": ph / max(1e-6, ph + pa), "p_dnb_a": pa / max(1e-6, ph + pa),
        "p_ah_h_minus1": pah_h1 / max(1e-6, 1.0 - pd), "p_ah_a_minus1": pah_a1 / max(1e-6, 1.0 - pd),
        "p_over15": _cal(po15, 1.08), "p_over25": _cal(po25, 1.08), "p_under25": _cal(1.0 - po25, 1.08), "p_over35": _cal(po35, 1.08),
        "p_btts": _cal(pb, 1.08), "p_btts_o25": _cal(pb_o25, 1.08),
        "p_wtn_h": _cal(pwtn_h, 1.08), "p_wtn_a": _cal(pwtn_a, 1.08),
        "p_1h_h": sum(g1[i][j] for i in range(5) for j in range(5) if i > j),
        "p_1h_d": sum(g1[i][i] for i in range(5)),
        "p_1h_o05": sum(g1[i][j] for i in range(5) for j in range(5) if (i + j) >= 1),
        "htft": htft, "best_score": f"{bsc[0]}-{bsc[1]}",
        "best_score_odds": round(min(26.0, max(5.5, (1/max(0.04, bp))*0.92)), 2)
    }