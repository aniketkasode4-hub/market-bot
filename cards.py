"""Images. Font Pillow ke andar ka hai, isliye PC aur cloud par same dikhta hai."""
import io
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import config as C

W, H = 1280, 960
BG, PANEL, LINE = (13, 17, 26), (23, 29, 42), (44, 53, 72)
TXT, DIM = (240, 243, 248), (146, 157, 178)
GOLD, GREEN, RED = (240, 190, 70), (38, 194, 129), (240, 78, 88)
ACC = {"GOLD": GOLD, "BITCOIN": (247, 147, 26), "FED / US DATA": (92, 142, 255),
       "FOREX": (60, 200, 200), "INDIA": (255, 153, 51), "MARKETS": (170, 130, 250)}


LOGO = Image.open(Path(__file__).parent / "logo.png").convert("RGBA").resize((116, 116), Image.LANCZOS)


def font(s):
    return ImageFont.load_default(size=s)


def text(d, xy, s, size, fill=TXT, bold=False, anchor="ls"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor,
           stroke_width=max(1, size // 40) if bold and size >= 30 else 0, stroke_fill=fill)


def wrap(d, s, size, width):
    s = s.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "₹": "Rs "}))
    lines, cur = [], ""
    for w in s.split():
        if cur and d.textlength(f"{cur} {w}", font=font(size)) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur]


def base(title, now, accent=GOLD):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 10), fill=accent)
    im.paste(LOGO, (56, 32), LOGO)
    text(d, (196, 72), C.BRAND, 32, accent, True)
    text(d, (W - 60, 72), f"{now:%d %b %Y, %I:%M %p} IST", 26, DIM, anchor="rs")
    text(d, (196, 140), title, 52, TXT, True)
    text(d, (60, H - 30), "Education only. Not financial advice.", 22, DIM)
    return im, d


def rates(r, now, title, tip=None):
    im, d = base(title, now)
    rows = [("GOLD", "XAU/USD per ounce", f"${r['gold']:,.2f}", r["g_ch"], GOLD),
            ("SILVER", "XAG/USD per ounce", f"${r['silver']:,.2f}", r["s_ch"], (190, 200, 215)),
            ("BITCOIN", "BTC/USD", f"${r['btc']:,.0f}", r["b_ch"], ACC["BITCOIN"]),
            ("USD / INR", "1 US dollar", f"Rs {r['inr']:.2f}", r["i_ch"], ACC["FOREX"])]
    h, y = (118, 180) if tip else (142, 185)
    for name, sub, val, ch, col in rows:
        d.rounded_rectangle((60, y, W - 60, y + h - 14), 18, fill=PANEL)
        d.rounded_rectangle((60, y, 70, y + h - 14), 5, fill=col)
        m = y + (h - 14) // 2
        text(d, (100, m + 2), name, 38, TXT, True)
        text(d, (100, m + 34), sub, 23, DIM)
        text(d, (930, m + 17), val, 50, TXT, True, "rs")
        text(d, (W - 95, m + 14), f"{ch:+.2f}%", 36, GREEN if ch >= 0 else RED, True, "rs")
        y += h
    if tip:
        d.rounded_rectangle((60, y + 4, W - 60, H - 75), 18, outline=GOLD, width=2)
        text(d, (95, y + 54), "STRATEGY TIP", 24, GOLD, True)
        text(d, (95, y + 100), tip[0], 38, TXT, True)
        for i, ln in enumerate(wrap(d, tip[1], 27, W - 190)[:2]):
            text(d, (95, y + 142 + i * 34), ln, 27, DIM)
    else:
        text(d, (60, y + 40), "Gold 10 gram (international rate, without duty/GST)", 26, DIM)
        text(d, (60, y + 98), f"Rs {r['gold10']:,.0f}", 54, GOLD, True)
    return im


IMPACT = {"High": (222, 24, 24), "Medium": (245, 130, 20), "Low": (240, 205, 30)}


def folder(d, x, y, c):
    d.polygon([(x, y + 4), (x + 4, y), (x + 14, y), (x + 18, y + 5), (x + 36, y + 5), (x + 36, y + 26), (x, y + 26)],
              fill=c, outline=(90, 90, 90))


def calendar(rows, now, title, head):
    """Economic calendar jaisi table. rows = ek ya do din ke event, red wali line ubhri hui."""
    im, d = base(title, now, RED)
    ink, grey = (25, 28, 34), (110, 116, 128)
    size = 40
    while d.textlength(head, font=font(size)) > W - 200 and size > 24:
        size -= 2
    d.rounded_rectangle((60, 184, W - 60, 262), 14, fill=RED)
    text(d, (W / 2, 223), head, size, (255, 255, 255), True, "mm")
    y, h = 286, 50
    d.rectangle((60, y, W - 60, y + h), fill=(52, 84, 140))
    for x, s, a in ((85, "Date", "lm"), (195, "Time", "lm"), (345, "Currency", "lm"), (480, "Impact", "lm"),
                    (590, "Event", "lm"), (1055, "Forecast", "rm"), (1195, "Previous", "rm")):
        text(d, (x, y + h / 2), s, 24, (255, 255, 255), anchor=a)
    y += h
    h, last = min(78, (H - 80 - y) // len(rows)), None
    for e in rows:
        red = e["impact"] == "High"
        d.rectangle((60, y, W - 60, y + h), fill=(255, 226, 226) if red else (250, 251, 253))
        d.line((60, y, W - 60, y), fill=(214, 219, 228))
        m, col = y + h / 2, (190, 16, 16) if red else ink
        if e["at"].date() != last:
            last = e["at"].date()
            text(d, (85, m), f"{e['at']:%d %b}", 24, ink, anchor="lm")
        text(d, (195, m), f"{e['at']:%I:%M %p}".lstrip("0"), 26, col, anchor="lm")
        text(d, (365, m), e["cur"], 26, col, anchor="lm")
        folder(d, 498, m - 13, IMPACT.get(e["impact"], (170, 170, 170)))
        size, room = 30 if red else 26, 345
        while d.textlength(e["title"], font=font(size)) > room and size > 17:
            size -= 1
        text(d, (590, m), e["title"], size, col, red, "lm")
        text(d, (1055, m), e["forecast"], 25, ink if e["forecast"] != "-" else grey, anchor="rm")
        text(d, (1195, m), e["previous"], 25, ink if e["previous"] != "-" else grey, anchor="rm")
        y += h
    d.rectangle((60, 286, W - 60, y), outline=(150, 160, 180), width=2)
    return im


def news(n, at):
    acc = ACC.get(n["cat"], GOLD)
    im, d = base("MARKET NEWS", at, acc)
    w = d.textlength(n["cat"], font=font(30)) + 50
    d.rounded_rectangle((60, 225, 60 + w, 281), 28, fill=acc)
    text(d, (60 + w / 2, 253), n["cat"], 30, BG, True, "mm")
    size = 76
    while len(wrap(d, n["title"], size, W - 130)) > 5 and size > 40:
        size -= 4
    for i, ln in enumerate(wrap(d, n["title"], size, W - 130)[:6]):
        text(d, (60, 385 + i * int(size * 1.25)), ln, size, TXT, True)
    d.line((60, H - 125, W - 60, H - 125), fill=LINE, width=2)
    text(d, (60, H - 82), f"Source: {n['src']}", 28, acc, True)
    return im


def chart(a, now, sym, dp):
    col = {"BULLISH": GREEN, "BEARISH": RED}.get(a["trend"], GOLD)
    im, d = base(f"{sym}  1H", now, col)
    text(d, (W - 60, 140), f"{a['trend']}   {a['price']:,.{dp}f}", 44, col, True, "rs")
    b = a["bars"][-90:]
    x0, x1, y0, y1 = 60, W - 190, 190, H - 85
    mn, mx = min(x["l"] for x in b), max(x["h"] for x in b)
    span = mx - mn
    lv = [v for v in a["res"] + a["sup"] + list(a["supply"] or ()) + list(a["demand"] or ())
          if mn - span * .6 < v < mx + span * .6]
    mn, mx = min([mn] + lv) - span * .05, max([mx] + lv) + span * .05
    Y = lambda v: y1 - (v - mn) / (mx - mn) * (y1 - y0)
    d.rectangle((x0, y0, x1, y1), fill=(17, 22, 33))
    for i in range(1, 6):
        d.line((x0, y0 + (y1 - y0) * i / 6, x1, y0 + (y1 - y0) * i / 6), fill=(29, 36, 51))
    for k, c, n in (("supply", RED, "SUPPLY  OB+FVG"), ("demand", GREEN, "DEMAND  OB+FVG")):
        if a[k] and a[k][0] >= mn and a[k][1] <= mx:
            t, bt = Y(a[k][1]), max(Y(a[k][0]), Y(a[k][1]) + 4)
            d.rectangle((x0, t, x1, bt), fill=tuple(int(q * .3 + p * .7) for q, p in zip(c, (17, 22, 33))), outline=c)
            text(d, (x0 + 14, t - 8), n, 21, c, True)
    st = (x1 - x0 - 20) / len(b)
    for i, x in enumerate(b):
        cx = x0 + 10 + st * (i + .5)
        c = GREEN if x["c"] >= x["o"] else RED
        d.line((cx, Y(x["h"]), cx, Y(x["l"])), fill=c, width=2)
        t, bt = Y(max(x["o"], x["c"])), Y(min(x["o"], x["c"]))
        d.rectangle((cx - st * .34, t, cx + st * .34, max(bt, t + 1)), fill=c)
    used = [Y(a["price"])]
    for tag, vs, c in (("R", a["res"], RED), ("S", a["sup"], GREEN)):
        for i, v in enumerate(vs):
            if not mn < v < mx:
                continue
            y = Y(v)
            for x in range(int(x0), int(x1), 18):
                d.line((x, y, x + 9, y), fill=c, width=2)
            if all(abs(y - u) > 28 for u in used):
                text(d, (x1 + 12, y), f"{tag}{i + 1} {v:,.{dp}f}", 24, c, True, "lm")
                used.append(y)
    y = Y(a["price"])
    d.line((x0, y, x1, y), fill=GOLD, width=2)
    d.rounded_rectangle((x1 + 4, y - 18, W - 40, y + 18), 6, fill=GOLD)
    text(d, (x1 + 14, y), f"{a['price']:,.{dp}f}", 25, BG, True, "lm")
    return im


def levels(b, items, price, now, title, dp):
    """Candle + har level ka zone, entry, SL, TP."""
    im, d = base(title, now)
    f = lambda v: f"{v:,.{dp}f}"
    n0 = max(0, min([len(b) - 90] + [q["i"] - 4 for q in items if q["i"] > len(b) - 200]))
    v = b[n0:]
    P = [price] + [q[k] for q in items for k in ("e", "sl", "tp")]
    mn, mx = min([x["l"] for x in v] + P), max([x["h"] for x in v] + P)
    pad = (mx - mn) * .05
    mn, mx = mn - pad, mx + pad
    x0, xe, x1, y0, y1 = 60, 720, W - 60, 190, H - 85
    st = (xe - x0 - 10) / len(v)
    X = lambda i: x0 + 5 + st * (i - n0 + .5)
    Y = lambda p: y1 - (p - mn) / (mx - mn) * (y1 - y0)
    mix = lambda c, a: tuple(int(q * a + p * (1 - a)) for q, p in zip(c, (17, 22, 33)))
    d.rectangle((x0, y0, x1, y1), fill=(17, 22, 33))
    w = (x1 - xe - 20) / max(1, len(items))
    for n, q in enumerate(items):
        q["x"] = xe + 25 + n * w
        c = RED if q["sell"] else GREEN
        a, z = sorted((Y(q["e"]), Y(q["e"] + (q["sl"] - q["e"]) / 1.25)))
        d.rectangle((max(x0, X(q["i"])), a, q["x"], max(z, a + 4)), fill=mix(c, .3), outline=c)
        for p, k in ((q["sl"], RED), (q["tp"], GREEN)):
            a, z = sorted((Y(q["e"]), Y(p)))
            d.rectangle((q["x"], a, q["x"] + 60, z), fill=mix(k, .55))
    for i, x in enumerate(v, n0):
        c = GREEN if x["c"] >= x["o"] else RED
        d.line((X(i), Y(x["h"]), X(i), Y(x["l"])), fill=c, width=2)
        a, z = Y(max(x["o"], x["c"])), Y(min(x["o"], x["c"]))
        d.rectangle((X(i) - st * .34, a, X(i) + st * .34, max(z, a + 1)), fill=c)
    y = Y(price)
    d.line((x0, y, xe, y), fill=GOLD, width=2)
    d.rounded_rectangle((x0 + 8, y - 18, x0 + 148, y + 18), 6, fill=GOLD)
    text(d, (x0 + 78, y), f(price), 25, BG, True, "mm")
    for q in items:
        rows = sorted([[Y(q["tp"]), "TP", q["tp"], GREEN], [Y(q["e"]), "Entry", q["e"], TXT], [Y(q["sl"]), "SL", q["sl"], RED]])
        text(d, (q["x"], rows[0][0] - 14), "SELL" if q["sell"] else "BUY", 30, RED if q["sell"] else GREEN, True)
        rows[1][0] = max(rows[1][0], rows[0][0] + 26)
        rows[2][0] = max(rows[2][0], rows[1][0] + 26)
        for yy, n, p, c in rows:
            text(d, (q["x"] + 70, yy), f"{n} {f(p)}", 23, c, True, "lm")
    if not items:
        text(d, ((xe + x1) / 2, (y0 + y1) / 2), "No fresh level nearby", 28, DIM, anchor="mm")
    return im


def pairs(rows, now):
    im, d = base("CURRENCY LEVELS  H4", now)
    for x, s in ((95, "PAIR"), (400, "SIDE"), (690, "ENTRY"), (930, "STOP LOSS"), (1185, "TARGET")):
        text(d, (x, 196), s, 22, DIM, anchor="ls" if x < 500 else "rs")
    y, h = 210, 111
    for p, dp, price, items in rows:
        d.rounded_rectangle((60, y, W - 60, y + h - 12), 16, fill=PANEL)
        text(d, (95, y + 46), p, 36, TXT, True)
        text(d, (95, y + 78), f"Now {price:.{dp}f}", 22, DIM)
        for n, q in enumerate(items):
            yy, c = y + (50 if len(items) == 1 else 28 + n * 43), RED if q["sell"] else GREEN
            text(d, (400, yy), "SELL" if q["sell"] else "BUY", 28, c, True, "lm")
            for x, k, cc in ((690, "e", TXT), (930, "sl", RED), (1185, "tp", GREEN)):
                text(d, (x, yy), f"{q[k]:.{dp}f}", 28, cc, anchor="rm")
        if not items:
            text(d, (400, y + 50), "No fresh level nearby", 26, DIM, anchor="lm")
        y += h
    return im


def png(im):
    f = io.BytesIO()
    im.save(f, "PNG")
    return f.getvalue()
