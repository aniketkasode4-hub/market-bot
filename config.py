"""Sab settings yahin hain. Token aur group ID yahan KABHI mat likhna."""
BRAND = "BIG BULL TRADER"      # image ke upar ka naam
SLOTS = {                            # IST time
    "rates": "08:00",                # rate card
    "rednews": "08:05",              # red folder news ki calendar photo (ho tabhi)
    "redpoll": "08:06",              # usi news par Buy / Sell poll
    "levels": "09:00",               # gold ke level (entry, SL, TP)
    "pairs": "09:05",                # 6 currency pair ke H4 level
    "gold": "14:00",                 # XAUUSD chart (Mon-Fri)
    "btc": "17:00",                  # Bitcoin chart
    "summary": "21:00",              # din ka summary + strategy tip
}
GRACE = {"rednews": 14, "redpoll": 14}   # in post ke liye alag se kitne ghante late chalega
POLL_OPTIONS = ["📈 Buy (Gold upar jayega)", "📉 Sell (Gold neeche jayega)", "↔️ Sideways"]
EVERY_DAY = {"rednews", "redpoll"}               # chhutti ke din bhi (baaki slot sirf trading day)
LOOP_MINUTES = 330                   # ek run itni der chalta hai
PAIRS = {                            # Yahoo naam, decimal, spread
    "EURUSD": ("EURUSD=X", 5, .00012), "GBPUSD": ("GBPUSD=X", 5, .00012), "USDJPY": ("JPY=X", 3, .015),
    "GBPJPY": ("GBPJPY=X", 3, .03), "USDCAD": ("CAD=X", 5, .00012), "AUDUSD": ("AUDUSD=X", 5, .00012),
}
SLOT_GRACE_HOURS = 6                 # itni der tak late post chalegi
RED_CURRENCIES = {"USD"}             # jaise {"USD", "EUR", "GBP"}
RED_REMIND_MINUTES = 75              # news se itne minute pehle tak reminder
NEWS_MAX_PER_DAY = 8
NEWS_GAP_MINUTES = 60
NEWS_MAX_AGE_HOURS = 5
NEWS_HOURS = (7, 23)                 # sirf is time ke beech news post hogi
NEWS_MIN_SCORE = 3                   # badhao = kam news, ghatao = zyada news
FEEDS = {
    "ET Commodities": "https://economictimes.indiatimes.com/markets/commodities/rssfeeds/1808152121.cms",
    "Mint": "https://www.livemint.com/rss/markets",
    "Cointelegraph": "https://cointelegraph.com/rss",
    "Investing.com": "https://www.investing.com/rss/news_11.rss",
    "CNBC": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "Economic Times": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "Federal Reserve": "https://www.federalreserve.gov/feeds/press_monetary.xml",
}
# (category, score, pattern)
TOPICS = [
    ("GOLD", 5, r"\bgold\b|\bxau|bullion|precious metals?"),
    ("FED / US DATA", 4, r"\bfed\b|\bfomc\b|federal reserve|\bcpi\b|\bpce\b|nonfarm|\bnfp\b|payrolls|jobless claims|us inflation|treasury yields?"),
    ("BITCOIN", 3, r"\bbitcoin\b|\bbtc\b"),
    ("FOREX", 3, r"us dollar|dollar index|\bdxy\b|\btariffs?\b"),
    ("INDIA", 3, r"\brbi\b|\brupee\b"),
    ("MARKETS", 2, r"\bsilver\b|\bnifty\b|\bsensex\b|crude|oil prices?|\bopec\b|wall street|s&p 500|nasdaq"),
]
BLOCK = (r"according to fxstreet data|prediction|to buy|how to|opinion|explained|sponsored|dividend|"
         r"podcast|giveaway|casino|gold medal|gold card|interview|week ahead|\bquiz\b|what went right|\?$")
TIPS = [
    ("Risk pehle, profit baad mein", "Ek trade mein account ka 1% se zyada risk mat lo. 10 loss lagatar aaye tab bhi game mein rahoge."),
    ("Order Block kahan dekhein", "Demand OB swing BOTTOM par, supply OB swing TOP par. Beech range ke OB aksar fail hote hain."),
    ("BOS vs CHOCH", "BOS = trend jaari hai. CHOCH = trend badalne ka pehla ishara. CHOCH ke baad confirmation ka wait karo."),
    ("FVG ka sahi use", "Fair Value Gap akela kaafi nahi. OB ke saath mile (DFVG / SFVG) tab zone zyada mazboot hota hai."),
    ("Red folder news", "CPI, NFP, FOMC ke time spread badhta hai aur stop slip hota hai. News se pehle nayi entry se bacho."),
    ("Higher timeframe pehle", "Zone M30 ya upar se lo, entry chhote timeframe par dhundo. Ulta karoge to noise mein phasoge."),
    ("Candle close ka wait", "Level sirf wick se toota to breakout nahi. Body close dekho, phir faisla lo."),
    ("Stop loss ki jagah", "Stop zone ke paar rakho, apni marzi ke number par nahi. Stop bada lage to lot size chhota karo."),
    ("Risk : Reward", "Kam se kam 1:2 dhundo. 40% win rate par bhi 1:2 se hisaab positive rehta hai (kharche se pehle)."),
    ("Overtrading", "Din ke 2 loss ke baad screen band. Revenge trade sabse mehnga trade hota hai."),
    ("Dollar aur Gold", "Gold aksar US dollar aur bond yields ke ulta chalta hai. Entry se pehle DXY par ek nazar daalo."),
    ("Trading journal", "Har trade ka screenshot aur reason likho. 30 trade ke baad apni galti khud dikhne lagegi."),
]
