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
POLL_OPTIONS = ["📈 Buy (Gold goes up)", "📉 Sell (Gold goes down)", "↔️ Sideways"]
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
    ("Risk First, Profit Second", "Risk no more than 1% of your account on a single trade. Ten losses in a row should not take you out of the game."),
    ("Where to Look for Order Blocks", "Look for demand OBs at swing lows and supply OBs at swing highs. OBs in the middle of a range often fail."),
    ("BOS vs CHOCH", "BOS signals trend continuation. CHOCH is the first hint of a reversal. Wait for confirmation after a CHOCH."),
    ("Using Fair Value Gaps", "An FVG alone is not enough. When it lines up with an order block, the zone is considered stronger."),
    ("Red Folder News", "Spreads widen and stops can slip around CPI, NFP and FOMC. Avoid opening new trades just before the release."),
    ("Higher Timeframe First", "Mark your zones on M30 or higher, then look for entries on a lower timeframe. The reverse leads to noise."),
    ("Wait for the Candle Close", "A wick through a level is not a breakout. Wait for the candle body to close beyond it before deciding."),
    ("Stop Loss Placement", "Place the stop beyond the zone, not at a random number. If the stop is too wide, reduce the lot size."),
    ("Risk to Reward", "Aim for at least 1:2. Even a 40% win rate stays positive at 1:2, before trading costs."),
    ("Avoid Overtrading", "Stop for the day after two losses. Revenge trades are often the most expensive ones."),
    ("The Dollar and Gold", "Gold often moves opposite to the US dollar and bond yields. Check the DXY before you enter."),
    ("Keep a Trading Journal", "Save a screenshot and a reason for every trade. After 30 trades, your mistakes become clear."),
]
