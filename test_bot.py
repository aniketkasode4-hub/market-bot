"""python test_bot.py : internet ya Telegram ke bina rules check karta hai."""
import os, tempfile
from datetime import datetime, timedelta
from pathlib import Path
import bot

T = lambda d, h, m=0: datetime(2026, 12, d, h, m, tzinfo=bot.IST)
new = lambda: dict(slots={}, red={}, news=[])

# slots: time par, ek hi baar, late hone par bhi, par bahut late nahi
assert list(bot.due_slots(T(28, 7, 59), new())) == []
assert list(bot.due_slots(T(28, 8, 7), new())) == ["rates", "rednews", "redpoll"]
assert list(bot.due_slots(T(28, 8, 22), dict(new(), slots={"2026-12-28:rates": "x"}))) == ["rednews", "redpoll"]
assert list(bot.due_slots(T(28, 14, 30), new())) == ["rednews", "redpoll", "levels", "pairs", "gold"]

# chhutti: sirf news
D = lambda y, m, d: datetime(y, m, d, 9, tzinfo=bot.IST)
for d in (D(2026, 12, 26), D(2026, 12, 27), D(2026, 12, 25), D(2027, 1, 1), D(2027, 3, 26), D(2028, 4, 14)):
    assert not bot.trading_day(d.date()), d
    assert list(bot.due_slots(d, new())) == ["rednews", "redpoll"]
for d in (D(2026, 12, 28), D(2026, 12, 31), D(2027, 1, 4), D(2027, 3, 25), D(2027, 3, 29)):
    assert bot.trading_day(d.date()), d

# red folder reminder
ev = [dict(title="CPI", cur="USD", at=T(28, 19), forecast="-", previous="-", impact="High"),
      dict(title="Core CPI", cur="USD", at=T(28, 19), forecast="-", previous="-", impact="High")]
assert not bot.due_red(T(28, 17, 30), new(), ev)
g = bot.due_red(T(28, 18, 7), new(), ev)
assert len(g) == 1 and len(g[T(28, 19)]) == 2
assert not bot.due_red(T(28, 18, 22), dict(new(), red={T(28, 19).isoformat(): "x"}), ev)
assert not bot.due_red(T(28, 19, 5), new(), ev)

# news filter
ok = lambda t: bot.classify(t)[1] >= bot.C.NEWS_MIN_SCORE
for t in ("Gold hits record high", "Fed raises rates by 25 bps", "Bitcoin falls below $45K", "Rupee slides to record low"):
    assert ok(t), t
for t in ("Goldman Sachs hires new CEO", "3 alcohol stocks to buy", "Gold medal for India", "Bitcoin price prediction 2027",
          "Tech CEO interview tip", "India Gold price today: Gold rises, according to FXStreet data", "Federer returns"):
    assert not ok(t), t

# news limits
n = lambda t, l="l": dict(title=t, link=l)
s = dict(new(), news=[dict(n("Gold rises as dollar retreats", "a"), at=T(28, 10).isoformat())])
assert bot.pick_news(T(28, 10, 30), s, [n("Fed cuts rates")]) is None
assert bot.pick_news(T(28, 11, 5), s, [n("Gold rises as dollar retreats again"), n("Fed cuts rates")])["title"] == "Fed cuts rates"
assert bot.pick_news(T(28, 2), new(), [n("Fed cuts rates")]) is None
full = dict(new(), news=[dict(n(str(i), str(i)), at=T(28, 8).isoformat()) for i in range(8)])
assert bot.pick_news(T(28, 20), full, [n("Fed cuts rates")]) is None

# red news: raat 12 ke baad wali bhi "aaj" mein, poll ek hi, beeti hui nahi
real, cal = bot.red_events, [dict(title="FOMC Meeting Minutes", cur="USD", impact="High", at=T(31, 0, 30), forecast="-", previous="-"),
                             dict(title="Unemployment Claims", cur="USD", impact="Low", at=T(31, 19), forecast="188K", previous="181K")]
bot.cal_cached = lambda: cal
p = bot.post_redpoll(T(30, 15))
assert "Aaj raat 12:30 AM: USD FOMC Meeting Minutes" in p["question"] and 2 <= len(p["options"]) <= 10
assert all(len(o) <= 100 for o in p["options"])
assert "FOMC" in bot.post_rednews(T(30, 15))[1] and "Unemployment" not in bot.post_rednews(T(30, 15))[1]
assert bot.post_redpoll(T(31, 9)) is None and bot.post_rednews(T(29, 9)) is None

# poora run: fake Telegram; fail hone par dobara koshish, pass hone par repeat nahi
class Clock(datetime):
    @classmethod
    def now(cls, tz=None): return T(28, 18, 7)
bot.datetime = Clock
bot.STATE = Path(tempfile.mkdtemp()) / "state.json"
bot.red_events, bot.POSTS = lambda: ev, {k: (lambda now: ("img", "cap")) for k in bot.POSTS}
bot.news = lambda *a: [dict(n("Gold <b>&"), src="X", cat="GOLD", at=T(28, 18))]
sent = []
def broken(p): raise RuntimeError("down")
bot.send = broken
assert bot.auto() == 1
assert not bot.load()["slots"] and not bot.load()["red"]
bot.send = sent.append
assert bot.auto() == 0 and len(sent) == 6, len(sent)      # alert + rednews + poll + gold (late) + btc + news
assert "&lt;b&gt;&amp;" in sent[5][1]
assert bot.auto() == 0 and len(sent) == 6

# token kabhi log mein na aaye
os.environ["TELEGRAM_BOT_TOKEN"] = "123:SECRET"
def boom(url, **k): raise bot.requests.ConnectionError(url)
bot.requests.post = boom
try:
    bot.tg("getMe")
except RuntimeError as e:
    assert "SECRET" not in str(e) and e.__suppress_context__
print("SAB TEST PASS")

# poll Telegram ko sahi roop mein jaaye
import json
os.environ["TELEGRAM_CHAT_ID"] = "-1"
got = {}
class R:
    def json(self): return dict(ok=True, result=1)
bot.requests.post = lambda url, **k: got.update(url=url, **k) or R()
import importlib; importlib.reload(bot); bot.requests.post = lambda url, **k: got.update(url=url, **k) or R()
bot.send(p)
assert got["url"].endswith("/sendPoll") and len(json.loads(got["data"]["options"])) == 3 and "caption" not in got["data"]
print("POLL PASS")
