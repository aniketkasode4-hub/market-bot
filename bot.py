"""Telegram market bot.  python bot.py loop | auto | preview | test | demo | chatid"""
import html, json, os, re, statistics, subprocess, sys, time
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as ET
import requests
import config as C
import cards
import levels as LV

IST = timezone(timedelta(hours=5, minutes=30))
HERE = Path(__file__).parent
STATE = HERE / "state.json"
UA = {"User-Agent": "Mozilla/5.0 (market-bot)"}
NOTE = "\n\n<i>For educational purposes only. Not financial advice.</i>"
esc = html.escape


# ---------- data ----------
def get(url, tries=3):
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=25)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def bars(symbol, interval, rng):
    err = None
    for host in ("query1", "query2"):
        try:
            res = get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{symbol}"
                      f"?interval={interval}&range={rng}", 2).json()["chart"]["result"][0]
            q = res["indicators"]["quote"][0]
            out = [dict(t=t, o=o, h=h, l=l, c=c) for t, o, h, l, c in
                   zip(res["timestamp"], q["open"], q["high"], q["low"], q["close"])
                   if None not in (o, h, l, c)]
            if len(out) < 2:
                raise ValueError(f"{symbol}: data kam hai")
            return out, res["meta"]
        except Exception as e:
            err = e
    raise err


def spot(sym):
    return float(get(f"https://api.gold-api.com/price/{sym}").json()["price"])


def quote(symbol):
    b, meta = bars(symbol, "1d", "10d")
    price = float(meta.get("regularMarketPrice") or b[-1]["c"])
    return price, (price / b[-2]["c"] - 1) * 100, meta["regularMarketTime"]


def rates():
    g_f, g_ch, g_t = quote("GC=F")
    _, s_ch, _ = quote("SI=F")
    btc, b_ch, _ = quote("BTC-USD")
    inr, i_ch, _ = quote("INR=X")
    gold, silver = spot("XAU"), spot("XAG")
    if abs(gold / g_f - 1) > 0.05:
        raise ValueError("Gold ke do source match nahi kar rahe, post roki")
    return dict(gold=gold, silver=silver, btc=btc, inr=inr, g_ch=g_ch, s_ch=s_ch, b_ch=b_ch,
                i_ch=i_ch, gold10=gold * inr / 31.1035 * 10, closed=time.time() - g_t > 6 * 3600)


def calendar():
    out = []
    for e in get("https://nfs.faireconomy.media/ff_calendar_thisweek.json").json():
        if e.get("impact") in cards.IMPACT:
            out.append(dict(title=e["title"], cur=e["country"], impact=e["impact"],
                            at=datetime.fromisoformat(e["date"]).astimezone(IST),
                            forecast=e.get("forecast") or "-", previous=e.get("previous") or "-"))
    return sorted(out, key=lambda e: e["at"])


CAL = {}


def cal_cached():
    """Calendar site baar-baar poochhne par rok deti hai, isliye ghante mein ek baar."""
    if time.time() - CAL.get("t", 0) > 3600:
        CAL.update(ev=calendar(), t=time.time())
    return CAL["ev"]


def red_events():
    return [e for e in cal_cached() if e["impact"] == "High" and e["cur"] in C.RED_CURRENCIES]


def parse_date(s):
    s = (s or "").strip()
    try:
        d = parsedate_to_datetime(s)
    except (ValueError, TypeError):
        try:
            d = datetime.fromisoformat(s)
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def classify(title):
    t = title.lower()
    if re.search(C.BLOCK, t):
        return None, 0
    hits = [(s, c) for c, s, p in C.TOPICS if re.search(p, t)]
    return (max(hits)[1], sum(s for s, _ in hits)) if hits else (None, 0)


def words(t):
    return {w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 2}


def similar(a, b):
    a, b = words(a), words(b)
    return bool(a and b) and len(a & b) / len(a | b) >= 0.45


def news(now, max_age):
    items = []

    def fetch(feed):
        try:
            return feed[0], ET.fromstring(get(feed[1], 2).content)
        except Exception as e:
            print(f"warning: {feed[0]} feed nahi mila ({type(e).__name__})")
            return feed[0], None

    with ThreadPoolExecutor(len(C.FEEDS)) as pool:
        feeds = list(pool.map(fetch, C.FEEDS.items()))
    for src, root in feeds:
        if root is None:
            continue
        for it in root.iter("item"):
            title = html.unescape((it.findtext("title") or "").strip())
            link = (it.findtext("link") or "").strip()
            d = parse_date(it.findtext("pubDate"))
            if not title or not link.startswith("http") or not d:
                continue
            age = (now - d).total_seconds() / 3600
            cat, score = classify(title)
            if cat and score >= C.NEWS_MIN_SCORE and -0.5 <= age <= max_age:
                items.append(dict(title=title, link=link, src=src, cat=cat, score=score, at=d))
    return sorted(items, key=lambda i: (-i["score"], -i["at"].timestamp()))


# ---------- chart analysis ----------
def ema(v, n):
    k, e = 2 / (n + 1), v[0]
    for x in v:
        e = x * k + e * (1 - k)
    return e


def pivots(b, n=5):
    hi, lo = [], []
    for i in range(n, len(b) - n):
        win = b[i - n:i + n + 1]
        if b[i]["h"] == max(x["h"] for x in win):
            hi.append(i)
        if b[i]["l"] == min(x["l"] for x in win):
            lo.append(i)
    return hi, lo


def nearest(levels, price, above, gap):
    out = []
    for v in sorted((v for v in levels if (v > price) == above), key=lambda v: abs(v - price)):
        if abs(v - price) >= gap / 2 and all(abs(v - o) >= gap for o in out):
            out.append(v)
    return out[:2]


def zone(b, idx, demand, price):
    """Swing extreme ka order block + FVG, jo abhi tak toota na ho. Sabse paas wala."""
    found = []
    for i in idx:
        ob = next((j for j in range(i, max(i - 4, -1), -1) if (b[j]["c"] < b[j]["o"]) == demand), None)
        if ob is None:
            continue
        lo, hi = b[ob]["l"], b[ob]["h"]
        if demand:
            lo = min(lo, b[i]["l"])
            fvg = any(b[k + 1]["l"] > b[k - 1]["h"] for k in range(i + 1, min(i + 5, len(b) - 1)))
            ok = all(x["c"] >= lo for x in b[i + 1:]) and hi < price
        else:
            hi = max(hi, b[i]["h"])
            fvg = any(b[k + 1]["h"] < b[k - 1]["l"] for k in range(i + 1, min(i + 5, len(b) - 1)))
            ok = all(x["c"] <= hi for x in b[i + 1:]) and lo > price
        if fvg and ok:
            found.append((lo, hi))
    return min(found, key=lambda z: abs((z[0] + z[1]) / 2 - price)) if found else None


def analyse(b, price, d=None):
    # futures ko spot par laane ke liye shift
    d = price - b[-1]["c"] if d is None else d
    b = [dict(t=x["t"], o=x["o"] + d, h=x["h"] + d, l=x["l"] + d, c=x["c"] + d) for x in b]
    closes = [x["c"] for x in b]
    e50, e200 = ema(closes, 50), ema(closes, 200)
    trend = ("BULLISH" if price > e50 > e200 else "BEARISH" if price < e50 < e200 else "SIDEWAYS")
    hi, lo = pivots(b)
    atr = sum(x["h"] - x["l"] for x in b[-50:]) / len(b[-50:])
    return dict(bars=b, price=price, trend=trend,
                res=nearest([b[i]["h"] for i in hi], price, True, atr * 2),
                sup=nearest([b[i]["l"] for i in lo], price, False, atr * 2),
                supply=zone(b, hi, False, price), demand=zone(b, lo, True, price))


# ---------- gold futures -> spot ----------
SPOTS = []                                            # (samay, spot): loop har chakkar mein ek jodta hai


def note_spot():
    SPOTS.append((time.time(), spot("XAU")))
    del SPOTS[:-24]


def gold_offset():
    """spot - futures. Yahoo ka futures ~10 min late hota hai, isliye ek hi minute ke bhaav milate hain."""
    b, _ = bars("GC=F", "1m", "1d")
    at = {x["t"] // 60: x["c"] for x in b}
    d = [s - at[int(t // 60)] for t, s in SPOTS if int(t // 60) in at]
    return statistics.median(d) if len(d) >= 3 else spot("XAU") - b[-1]["c"]


# ---------- posts: har function (image, caption) ya None deta hai ----------
def arrow(x):
    return f"{'🟢' if x >= 0 else '🔴'} {x:+.2f}%"


def rate_lines(r):
    return (f"🥇 Gold: <b>${r['gold']:,.2f}</b>  {arrow(r['g_ch'])}\n"
            f"🥈 Silver: <b>${r['silver']:,.2f}</b>  {arrow(r['s_ch'])}\n"
            f"₿ Bitcoin: <b>${r['btc']:,.0f}</b>  {arrow(r['b_ch'])}\n"
            f"💵 USD/INR: <b>₹{r['inr']:.2f}</b>  {arrow(r['i_ch'])}\n\n"
            f"🇮🇳 Gold 10g: <b>₹{r['gold10']:,.0f}</b>\n<i>(international rate, excluding duty and GST)</i>")


def post_rates(now):
    r = rates()
    cl = "\n⏸ <i>The gold market is closed. These are the last traded rates.</i>" if r["closed"] else ""
    return cards.rates(r, now, "TODAY'S RATES"), f"☀️ <b>Today's Market Rates</b> | {now:%d %b %Y}\n\n{rate_lines(r)}{cl}"


def event_lines(ev, now):
    return "\n\n".join(f"🔴 <b>{when(e, now)}</b> IST, {e['cur']} <b>{esc(e['title'])}</b>\n"
                       f"     Forecast: {esc(e['forecast'])} | Previous: {esc(e['previous'])}" for e in ev)


def red_today(now):
    """Ab se agli subah 8:05 tak ki red news (raat 12 ke baad wali bhi aaj mein)."""
    end = now.replace(hour=8, minute=5, second=0, microsecond=0)
    if end <= now:
        end += timedelta(days=1)
    return [e for e in red_events() if now < e["at"] < end]


def when(e, now):
    late = e["at"].date() != now.date()
    return ("Tonight " if late else "Today ") + f"{e['at']:%I:%M %p}".lstrip("0")


def calendar_card(ev, now, title):
    """Red news jis din ki hai us din ka calendar; jagah kam ho to pehle red, phir USD."""
    days = {e["at"].date() for e in ev}
    rows = [e for e in cal_cached() if e["at"].date() in days and e["at"] >= now - timedelta(hours=12)] or ev
    rank = {"High": 0, "Medium": 1, "Low": 2}
    rows = sorted(rows, key=lambda e: (e not in ev, e["cur"] not in C.RED_CURRENCIES, rank[e["impact"]], e["at"]))[:9]
    names = ", ".join(dict.fromkeys(e["title"] for e in ev))
    head = f"{ev[0]['cur']}: {names}  |  {ev[0]['at']:%I:%M %p} IST".replace("|  0", "|  ")
    return cards.calendar(sorted(rows, key=lambda e: e["at"]), now, title, head)


def post_rednews(now):
    ev = red_today(now)
    if not ev:
        return None
    return (calendar_card(ev, now, "RED FOLDER NEWS TODAY"),
            f"🚨 <b>High-Impact News Today</b>\n\n{event_lines(ev[:5], now)}\n\n"
            "⚠️ Gold can move sharply around this release. Manage your risk." + NOTE)


def post_redpoll(now):
    ev = red_today(now)
    if not ev:
        return None
    names = ", ".join(dict.fromkeys(e["title"] for e in ev[:3]))
    return dict(question=f"🔴 {when(ev[0], now)}: {ev[0]['cur']} {names}. What is your bias on Gold (XAUUSD)?"[:300],
                options=C.POLL_OPTIONS)


def post_gold(now):
    b, meta = bars("GC=F", "1h", "1mo")
    if time.time() - meta["regularMarketTime"] > 6 * 3600 and not os.environ.get("PREVIEW"):
        return None                                   # weekend / holiday
    return chart_post(now, "XAUUSD", "🥇 <b>Gold (XAUUSD) Analysis</b>", analyse(b, spot("XAU"), gold_offset()), 2)


def post_btc(now):
    b, _ = bars("BTC-USD", "1h", "1mo")
    return chart_post(now, "BTCUSD", "₿ <b>Bitcoin Analysis</b>", analyse(b, b[-1]["c"]), 0)


def chart_post(now, sym, head, a, dp):
    f = lambda v: f"{v:,.{dp}f}"
    L = [f"{head} | 1H", "", f"💰 Price: <b>${f(a['price'])}</b>",
         f"📊 Trend: <b>{a['trend']}</b> <i>(EMA 50/200)</i>", ""]
    if a["res"]:
        L.append("🔺 Resistance: " + " | ".join(f(v) for v in a["res"]))
    if a["sup"]:
        L.append("🔻 Support: " + " | ".join(f(v) for v in a["sup"]))
    for k, n in (("supply", "🟥 Supply zone (OB+FVG)"), ("demand", "🟩 Demand zone (OB+FVG)")):
        if a[k]:
            L.append(f"{n}: {f(a[k][0])} - {f(a[k][1])}")
    return cards.chart(a, now, sym, dp), "\n".join(L) + NOTE


LEVEL_NOTE = ("\n\n📌 <i>Entry is at the first touch of the zone. In backtests, only about 3 to 4 out of 10 such levels "
              "reached TP, so always use a stop loss.</i>" + NOTE)


def level_lines(items, dp):
    return "\n".join(f"{'🔴 SELL' if x['sell'] else '🟢 BUY'}  <b>{x['e']:,.{dp}f}</b> | SL {x['sl']:,.{dp}f} | TP {x['tp']:,.{dp}f}"
                     for x in items) or "No fresh level nearby"


def post_levels(now):
    off, shift = gold_offset(), lambda b, o: [dict(x, **{k: x[k] + o for k in "ohlc"}) for x in b]
    out, h1 = [], None
    for tf, rng in (("H1", "3mo"), ("H4", "6mo"), ("M30", "1mo")):
        raw, meta = bars("GC=F", "30m" if tf == "M30" else "1h", rng)
        if time.time() - meta["regularMarketTime"] > 6 * 3600 and not os.environ.get("PREVIEW"):
            return None
        b = LV.candles(raw, tf, 18)
        it = [dict(x, **{k: x[k] + off for k in ("e", "sl", "tp")}) for x in LV.nearest(*b, .6, .03)]
        h1 = h1 or (shift(b[1], off), it)
        out.append(f"<b>{tf}</b>\n{level_lines(it, 2)}")
    return (cards.levels(*h1, spot("XAU"), now, "XAUUSD  H1 LEVELS", 2),
            f"🥇 <b>Gold Key Levels</b> | {now:%d %b}\n\n" + "\n\n".join(out) + LEVEL_NOTE)


def post_pairs(now):
    def one(p):
        sym, dp, cost = C.PAIRS[p]
        raw, _ = bars(sym, "1h", "6mo")
        return p, dp, raw[-1]["c"], LV.nearest(*LV.candles(raw, "H4", 17), cost, .03)
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(one, C.PAIRS))
    return (cards.pairs(rows, now),
            f"💱 <b>Currency Pairs Key Levels (H4)</b> | {now:%d %b}\n\n"
            + "\n\n".join(f"<b>{p}</b>\n{level_lines(it, dp)}" for p, dp, _, it in rows) + LEVEL_NOTE)


def post_summary(now):
    r = rates()
    head, tip = C.TIPS[now.date().toordinal() % len(C.TIPS)]
    return (cards.rates(r, now, "MARKET SUMMARY", (head, tip)),
            f"🌙 <b>Daily Market Summary</b> | {now:%d %b}\n\n{rate_lines(r)}\n\n"
            f"📚 <b>Strategy Tip: {esc(head)}</b>\n{esc(tip)}{NOTE}")


ICON = {"GOLD": "🥇", "BITCOIN": "₿", "FED / US DATA": "🏦", "FOREX": "💱", "INDIA": "🇮🇳"}


def post_news(n):
    return cards.news(n, n["at"].astimezone(IST)), (
        f"{ICON.get(n['cat'], '📰')} <b>{esc(n['title'][:300])}</b>\n\n"
        f"🔗 <a href=\"{esc(n['link'], quote=True)}\">Read more: {esc(n['src'])}</a>")


# ---------- telegram ----------
def tg(method, **kw):
    token = os.environ["TELEGRAM_BOT_TOKEN"].strip()
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/{method}", timeout=60, **kw).json()
    except (requests.RequestException, ValueError) as e:
        # URL mein token hota hai, isliye asli error text print nahi karte
        raise RuntimeError(f"Telegram connection error: {type(e).__name__}") from None
    if not r.get("ok"):
        err = RuntimeError(f"Telegram: {r.get('description')}")
        err.params = r.get("parameters") or {}
        raise err
    return r["result"]


def send(post):
    data = dict(chat_id=os.environ["TELEGRAM_CHAT_ID"].strip())
    if isinstance(post, dict):
        data.update(question=post["question"], options=json.dumps([dict(text=o) for o in post["options"]]))
    else:
        data.update(caption=post[1], parse_mode="HTML")
    for _ in range(3):
        try:
            if isinstance(post, dict):
                return tg("sendPoll", data=data)
            return tg("sendPhoto", data=data, files={"photo": ("post.png", cards.png(post[0]), "image/png")})
        except RuntimeError as e:
            p = getattr(e, "params", {})
            if p.get("migrate_to_chat_id"):
                data["chat_id"] = p["migrate_to_chat_id"]
            elif p.get("retry_after"):
                time.sleep(min(p["retry_after"] + 1, 60))
            else:
                raise
    raise RuntimeError("Telegram: 3 baar koshish fail")


def chatid():
    """Bot jis group mein hai wahin uski ID likh deta hai (log mein nahi)."""
    seen = {}
    for u in tg("getUpdates"):
        for v in u.values():
            if isinstance(v, dict) and v.get("chat", {}).get("type") in ("group", "supergroup", "channel"):
                seen[v["chat"]["id"]] = 1
    for cid in seen:
        try:
            tg("sendMessage", data=dict(chat_id=cid, text=f"Group ID: {cid}"))
        except RuntimeError as e:
            print(e)
    print(f"{len(seen)} group mile." if seen else "Koi group nahi mila: group mein ek message bhejo aur dobara chalao.")


# ---------- scheduler ----------
def load():
    s = json.loads(STATE.read_text("utf-8")) if STATE.exists() else {}
    for k, v in (("slots", {}), ("red", {}), ("news", [])):
        s.setdefault(k, v)
    return s


def save(s, now):
    cut = (now - timedelta(days=5)).isoformat()
    s["slots"] = {k: v for k, v in s["slots"].items() if v > cut}
    s["red"] = {k: v for k, v in s["red"].items() if v > cut}
    s["news"] = [n for n in s["news"] if n["at"] > cut]
    STATE.write_text(json.dumps(s, indent=1, ensure_ascii=False), "utf-8")


POSTS = dict(rates=post_rates, rednews=post_rednews, redpoll=post_redpoll, levels=post_levels, pairs=post_pairs, gold=post_gold, btc=post_btc, summary=post_summary)


def trading_day(d):
    """Shanivar, Ravivar, 25 Dec, 1 Jan aur Good Friday ko gold/forex band."""
    y = d.year
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    l = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * l) // 451
    n = h + l - 7 * m + 114
    good_friday = date(y, n // 31, n % 31 + 1) - timedelta(days=2)
    return d.weekday() < 5 and (d.month, d.day) not in ((12, 25), (1, 1)) and d != good_friday


def due_slots(now, state):
    for name, hm in C.SLOTS.items():
        if name not in C.EVERY_DAY and not trading_day(now.date()):
            continue                                  # chhutti: sirf news
        h, m = map(int, hm.split(":"))
        at = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if at <= now < at + timedelta(hours=C.GRACE.get(name, C.SLOT_GRACE_HOURS)) and f"{now:%Y-%m-%d}:{name}" not in state["slots"]:
            yield name


def due_red(now, state, events):
    groups = {}
    for e in events:
        left = (e["at"] - now).total_seconds() / 60
        if 0 < left <= C.RED_REMIND_MINUTES and e["at"].isoformat() not in state["red"]:
            groups.setdefault(e["at"], []).append(e)
    return groups


def pick_news(now, state, items):
    if not C.NEWS_HOURS[0] <= now.hour < C.NEWS_HOURS[1]:
        return None
    if sum(n["at"][:10] == f"{now:%Y-%m-%d}" for n in state["news"]) >= C.NEWS_MAX_PER_DAY:
        return None
    if state["news"] and now - datetime.fromisoformat(state["news"][-1]["at"]) < timedelta(minutes=C.NEWS_GAP_MINUTES):
        return None
    return next((i for i in items if not any(i["link"] == n["link"] or similar(i["title"], n["title"])
                                             for n in state["news"])), None)


def auto():
    now = datetime.now(IST)
    state, failed = load(), []

    def step(name, fn):
        try:
            fn()
        except Exception as e:
            failed.append(name)
            print(f"ERROR {name}: {type(e).__name__}: {e}")

    def red():
        for at, ev in due_red(now, state, red_events()).items():
            mins = int((at - now).total_seconds() // 60)
            send((calendar_card(ev, now, f"RED NEWS IN {mins} MIN"),
                  f"⏰ <b>High-Impact News in {mins} Minutes</b>\n\n{event_lines(ev, now)}\n\n"
                  "⚠️ Spreads and volatility may increase around the release." + NOTE))
            state["red"][at.isoformat()] = now.isoformat()
            save(state, now)
            print("posted: red alert")

    def slot(name):
        post = POSTS[name](now)
        if post:
            send(post)
        state["slots"][f"{now:%Y-%m-%d}:{name}"] = now.isoformat()
        save(state, now)
        print(f"{'posted' if post else 'nothing to post'}: {name}")

    def latest():
        if not pick_news(now, state, [dict(link="", title="")]):
            return                                    # limit ya raat: feed kholne ki zarurat nahi
        n = pick_news(now, state, news(now, C.NEWS_MAX_AGE_HOURS))
        if n:
            send(post_news(n))
            state["news"].append(dict(title=n["title"], link=n["link"], at=now.isoformat()))
            save(state, now)
            print("posted: news")

    step("red", red)
    for name in list(due_slots(now, state)):
        step(name, lambda: slot(name))
    step("news", latest)
    print("done", f"{now:%d %b %H:%M} IST")
    return 1 if failed else 0


def push_state():
    """Post hote hi state GitHub par, taaki agla run wahi post dobara na bheje."""
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, cwd=HERE, timeout=120)
    if not STATE.exists():
        return
    git("add", "state.json")
    if git("diff", "--cached", "--quiet").returncode:
        git("commit", "-qm", "state")
    if git("rev-list", "--count", "@{u}..HEAD").stdout.strip() in ("", "0"):
        return
    git("pull", "-q", "--rebase")
    if git("push", "-q").returncode:
        print("warning: state push nahi hua, agle chakkar mein phir koshish")


def loop():
    """Ek run mein ghanton chalta hai: har 5 minute par dekhta hai kya bhejna hai."""
    end = time.time() + C.LOOP_MINUTES * 60
    while True:
        for f in ([note_spot] if trading_day(datetime.now(IST).date()) else []) + [auto, push_state]:
            try:
                f()
            except Exception as e:
                print(f"ERROR {f.__name__}: {type(e).__name__}")
        sys.stdout.flush()
        wait = 300 - time.time() % 300 + 5
        if time.time() + wait > end:
            return 0
        time.sleep(wait)


def preview():
    """Telegram ke bina sample images banata hai: preview/ folder."""
    os.environ["PREVIEW"] = "1"
    out = HERE / "preview"
    out.mkdir(exist_ok=True)
    now = datetime.now(IST)
    posts = {k: POSTS[k](now) for k in ("rates", "levels", "pairs", "gold", "btc", "summary")}
    ev = red_events()
    print("red events this week:", [(e["title"], f"{e['at']:%d %b %H:%M}") for e in ev])
    if ev:
        posts["red"] = (calendar_card(ev[:1], now, "RED FOLDER NEWS TODAY"), event_lines(ev[:1], now))
    print("poll:", post_redpoll(now))
    items = news(now, 72)
    for i in items[:20]:
        print(i["score"], i["cat"], "|", i["src"], "|", i["title"])
    if items:
        posts["news"] = post_news(items[0])
    for k, (img, cap) in posts.items():
        img.save(out / f"{k}.png")
        assert len(re.sub("<[^>]+>", "", cap)) <= 1024, k
        print(f"\n--- {k}\n{cap}")
    return 0


def demo():
    """Har tarah ki post ka ek sample abhi group mein bhejta hai (state nahi badalta)."""
    os.environ["PREVIEW"] = "1"
    now, failed = datetime.now(IST), 0

    def red():
        ev = red_events()[:3]
        return [(calendar_card(ev[:1], now, "RED FOLDER NEWS (SAMPLE)"),
                 f"🚨 <b>Sample: high-impact news post</b>\n\n{event_lines(ev, now)}{NOTE}")] if ev else []

    def latest():
        out = []
        for n in news(now, 72):
            if len(out) < 3 and not any(similar(n["title"], o["title"]) for o in out):
                out.append(n)
        return [post_news(n) for n in out]

    for name, make in (("levels", lambda: [post_levels(now)]), ("pairs", lambda: [post_pairs(now)]), ("gold", lambda: [post_gold(now)]), ("btc", lambda: [post_btc(now)]),
                       ("red", red), ("news", latest)):
        try:
            posts = make()
            for img, cap in posts:
                send((img, "🧪 <b>TEST POST</b>\n" + cap))
                time.sleep(2)
            print(f"{name}: {len(posts)} posted")
        except Exception as e:
            failed = 1
            print(f"ERROR {name}: {type(e).__name__}: {e}")
    return failed


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "auto"
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if cmd == "auto":
        if not (os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID")):
            sys.exit(print("Setup baaki hai: GitHub Secrets mein token aur group ID daalo."))
        sys.exit(auto())
    elif cmd == "loop":
        sys.exit(loop())
    elif cmd == "preview":
        sys.exit(preview())
    elif cmd == "test":
        send(post_rates(datetime.now(IST)))
        print("Test post chali gayi.")
    elif cmd == "demo":
        sys.exit(demo())
    elif cmd == "chatid":
        chatid()
    else:
        sys.exit("use: loop | auto | preview | test | demo | chatid")
