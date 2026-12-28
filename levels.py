"""Supply/Demand + Order Block level: backtest wale hi niyam, sirf abhi tak anchhue level."""
from datetime import datetime, timedelta, timezone

EXPIRY, WIN, SWING = 500, 5, 10


def ny(t):
    u = datetime.fromtimestamp(t, timezone.utc)
    m = datetime(u.year, 3, 8, 7, tzinfo=timezone.utc)
    m += timedelta(days=(6 - m.weekday()) % 7)
    n = datetime(u.year, 11, 1, 6, tzinfo=timezone.utc)
    n += timedelta(days=(6 - n.weekday()) % 7)
    return u - timedelta(hours=4 if m <= u < n else 5)


def flip(b):
    return [dict(x, o=-x["o"], c=-x["c"], h=-x["l"], l=-x["h"]) for x in b]


def candles(raw, tf, start):
    """(chhoti candle, zone wali candle, aakhri poori candle ke baad ka index). start = NY din shuru."""
    raw = [dict(x, k=n) for n, x in enumerate(raw[:-1])]
    if tf != "H4":
        return raw, raw, len(raw)
    out, key = [], None
    for x in raw:
        d = ny(x["t"]) + timedelta(hours=24 - start)
        k = (d.date(), d.hour // 4)
        if k != key:
            out.append(dict(x))
            key = k
        else:
            y = out[-1]
            y["h"], y["l"], y["c"] = max(y["h"], x["h"]), min(y["l"], x["l"]), x["c"]
    if len(raw) - out[-1]["k"] < 4:                   # adhoori candle par faisla nahi
        return raw, out[:-1], out[-1]["k"]
    return raw, out, len(raw)


def breaks(b, n):
    """Swing low toote: (kab, kaunsa low)."""
    lo, out = None, []
    for i in range(2 * n, len(b)):
        p = i - n
        if b[p]["l"] == min(x["l"] for x in b[p - n:i + 1]):
            lo = p
        if lo is not None and b[i]["c"] < b[lo]["l"]:
            out.append((i, lo))
            lo = None
    return out


def bull_obs(b):
    out, a, A = [], None, []
    for i, x in enumerate(b):
        p = b[i - 1]["c"] if i else x["c"]
        tr = max(x["h"], p) - min(x["l"], p)
        a = tr if a is None else (a * 13 + tr) / 14
        A.append(a)
    for i in range(SWING + WIN + 15, len(b)):
        x, best = b[i], None
        if x["c"] <= x["o"]:
            continue
        for k in range(1, WIN + 1):
            q = b[i - k]
            if q["c"] < q["o"] and (best is None or q["l"] < b[best]["l"]):
                if (x["c"] > q["h"] and x["c"] - q["l"] >= A[i]
                        and all(b[j]["c"] <= q["h"] for j in range(i - k + 1, i))
                        and q["l"] <= min(y["l"] for y in b[i - k - SWING + 1:i - k + 1])):
                    best = i - k
        if best is not None:
            out.append((i, best, min(y["l"] for y in b[best:i + 1]), b[best]["h"]))
    return out


def zones(z):
    """Supply roop: (pata chalne wali candle, swing, top, bot, kism)."""
    out = {}
    for n in (4, 3, 2):
        for i, p in breaks(z, n):
            s = max(range(p, i + 1), key=lambda k: z[k]["h"])
            c = next((k for k in range(s, max(p - 1, s - 4), -1) if z[k]["c"] > z[k]["o"]), s)
            if s == i or z[i]["c"] >= z[c]["l"]:
                continue
            if (c, s) not in out or i < out[c, s][0]:
                out[c, s] = (i, s, z[s]["h"], z[c]["l"], "S/D")
    f = flip(z)
    return list(out.values()) + [(i, k, -lo, -hi, "OB") for i, k, lo, hi in bull_obs(f)
                                 if any(f[m + 1]["l"] > f[m - 1]["h"] for m in range(k + 1, i))]


def pending(raw, b, nxt, cost, rr=2):
    ends, out = [x["k"] for x in b[1:]] + [nxt], []
    for sell, r, z in ((True, raw, b), (False, flip(raw), flip(b))):
        for i, s, top, bot, kind in zones(z):
            if i + EXPIRY < len(b) or any(x["h"] >= bot for x in r[ends[i]:]):
                continue                              # purana ya chhua hua
            if kind == "S/D" and not any(
                    z[k]["h"] >= z[k - 1]["h"] and z[k]["h"] > z[k + 1]["h"] and z[k]["h"] > z[k - 2]["h"]
                    and z[k]["h"] < bot for k in range(s + 2, len(b) - 1)):
                continue                              # inducement nahi bana
            sl = top + (top - bot) * .25
            if sl - bot <= 3 * cost:
                continue
            g = 1 if sell else -1
            out.append(dict(sell=sell, kind=kind, e=bot * g, sl=sl * g, tp=(bot - rr * (sl - bot)) * g, i=s))
    return out


def nearest(raw, b, nxt, cost, near):
    """Har side ka sabse paas wala level."""
    px, p = raw[-1]["c"], pending(raw, b, nxt, cost)
    out = []
    for sell in (True, False):
        out += sorted((x for x in p if x["sell"] == sell and abs(x["e"] / px - 1) < near), key=lambda x: abs(x["e"] - px))[:1]
    return out
