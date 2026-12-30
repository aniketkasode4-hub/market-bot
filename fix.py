"""Ek baar ka kaam: purani posts ko English mein badalna (fix.json) aur Hindi poll ki jagah naya poll."""
import json, sys, time
from datetime import datetime
import bot, cards

OLD_POLL = 50


def call(method, data, files=None):
    data = dict(data, chat_id=CHAT[0])
    for _ in range(4):
        try:
            return bot.tg(method, data=data, **({"files": files()} if files else {}))
        except RuntimeError as e:
            p = getattr(e, "params", {})
            if p.get("migrate_to_chat_id"):
                CHAT[0] = data["chat_id"] = p["migrate_to_chat_id"]
            elif p.get("retry_after"):
                time.sleep(p["retry_after"] + 1)
            else:
                raise
    raise RuntimeError("4 baar koshish fail")


def picture(s):
    at = datetime.fromisoformat(s["at"]).replace(tzinfo=bot.IST)
    return cards.png(cards.rates(s["r"], at, "MARKET SUMMARY", s["tip"]))


def main():
    failed = 0
    call("getChat", {})
    for e in json.loads((bot.HERE / "fix.json").read_text("utf-8")):
        try:
            if e.get("summary"):
                img = picture(e["summary"])
                media = dict(type="photo", media="attach://photo", caption=e["caption"], parse_mode="HTML")
                call("editMessageMedia", dict(message_id=e["id"], media=json.dumps(media)),
                     lambda: {"photo": ("post.png", img, "image/png")})
            else:
                call("editMessageCaption", dict(message_id=e["id"], caption=e["caption"], parse_mode="HTML"))
            print("ok", e["id"])
        except RuntimeError as x:
            failed += "not modified" not in str(x)
            print("fail", e["id"], x)
        time.sleep(3)
    try:
        call("deleteMessage", dict(message_id=OLD_POLL))
        bot.send(bot.post_redpoll(datetime.now(bot.IST)))
        print("ok poll")
    except RuntimeError as x:
        failed += 1
        print("fail poll", x)
    return 1 if failed else 0


if __name__ == "__main__":
    CHAT = [bot.os.environ["TELEGRAM_CHAT_ID"].strip()]
    sys.exit(main())
