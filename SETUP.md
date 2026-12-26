# Telegram Market Bot: Setup

## 1. Bot banao
1. Telegram mein **@BotFather** kholo, `/newbot` bhejo, naam do.
2. Jo token mile use kisi ko mat bhejo (chat mein bhi nahi).
3. Bot ko **test group** mein add karke **Admin** banao, phir group mein ek message "hi" bhejo.

## 2. GitHub
1. github.com par ek nayi repository banao, naam `market-bot`, type **Public** (Public mein Actions free hai; token phir bhi chhupa rehta hai).
2. Is folder ki files us repo mein daalo (`.github` folder bhi zaroori hai, `preview` nahi).
3. Repo > Settings > Secrets and variables > Actions > New repository secret:
   - `TELEGRAM_BOT_TOKEN` = BotFather wala token

## 3. Group ID
1. Repo > Actions > Market Bot > Run workflow > `chatid` chuno. Bot group mein uski ID likh dega.
2. Wo ID (minus sign ke saath) `TELEGRAM_CHAT_ID` naam ke secret mein daalo.
3. Run workflow > `test`. Group mein rate card aana chahiye. Iske baad sab automatic hai.

## Real group par le jaana
Bot ko real group mein Admin banao, wahan "hi" bhejo, `chatid` dobara chalao, aur `TELEGRAM_CHAT_ID` secret badal do. Code nahi badalta.

## Badlaav
Naam, time, news ki limit, keywords aur strategy tips sab `config.py` mein hain.
Band karna ho: Actions > Market Bot > "..." > Disable workflow.
