import asyncio
import json
import re
import os
import random
import datetime
from playwright.async_api import async_playwright
from telegram import Bot

# ================= CONFIGURATION ================= #
WATCH_ITEMS = [
    {
        "url": "https://haloskins.com/market/809028340306935808",
        "name": "Specialist Gloves | Field Agent",
        "target_price": 170,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/809048464292970496",
        "name": "Sport Gloves | Big Game",
        "target_price": 200,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/809260969330081792",
        "name": "jaguar queen",
        "target_price": 67,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/553466268",
        "name": "backshot",
        "target_price": 64,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/553465885",
        "name": "Moto Gloves | Polygon",
        "target_price": 165,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/809211476137738240",
        "name": "Moto Gloves | Finish Line",
        "target_price": 125,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/553466218",
        "name": "Moto Gloves | POW!",
        "target_price": 120,
        "max_float": 0.2
    },
    {
        "url": "https://haloskins.com/market/553466218",
        "name": "Specialist Gloves | Mogul",
        "target_price": 130,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/810952364680151040",
        "name": "Moto Gloves | Smoke Out",
        "target_price": 140,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/553465883",
        "name": "Sport Gloves | Bronze Morph",
        "target_price": 135,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/809264899287547904",
        "name": "Specialist Gloves | Lt. Commander",
        "target_price": 135,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/553466228",
        "name": "Specialist Gloves | Crimson Web",
        "target_price": 200,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/553466056",
        "name": "Arboreal",
        "target_price": 55,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/809233523905527808",
        "name": "Hand Wraps | Giraffe",
        "target_price": 55,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/553466025",
        "name": "Hand Wraps | Overprint",
        "target_price": 125,
        "max_float": 0.25
    },
    {
        "url": "https://haloskins.com/market/809557847800152064",
        "name": "Hand Wraps | CAUTION!",
        "target_price": 160,
        "max_float": 0.25
    },
    {
    "url": "https://haloskins.com/market/553482694",
        "name": "Talon",
        "target_price": 215,
        "max_float": 0.90
},
]

CHECK_INTERVAL = 60  # seconds
HEADLESS = True
TELEGRAM_TOKEN = "8290368255:AAFUyX_N6RNOGJ3_fsuq_w_LGndxNXWM5mo"
CHAT_ID = "1440175984"
SEEN_FILE = "seen_items.json"
# ================================================== #

price_regex = re.compile(r"\$([0-9]+(?:\.[0-9]+)?)")
float_regex = re.compile(r"Float[^0-9]*([0-9]\.[0-9]{1,5})")

if os.path.exists(SEEN_FILE):
    with open(SEEN_FILE, "r") as f:
        seen_items = json.load(f)
else:
    seen_items = {}

# --- Helper functions --- #
async def extract_price(page):
    text = await page.inner_text("body")
    m = price_regex.search(text)
    return float(m.group(1)) if m else None

async def extract_float(page):
    text = await page.inner_text("body")
    m = float_regex.search(text)
    if m:
        return float(m.group(1))
    floats = re.findall(r"\b0\.[0-9]{1,5}\b", text)
    for f in floats:
        val = float(f)
        if 0 < val < 1:
            return val
    return None

async def send_telegram_message(bot, message):
    try:
        await bot.send_message(chat_id=CHAT_ID, text=message)
        print("✅ Telegram alert sent.")
    except Exception as e:
        print(f"❌ Telegram send failed: {e}")

# --- Core logic --- #
async def check_item(bot, browser, item):
    global seen_items

    print(f"🔍 Checking {item['name']} ... [Target ≤ ${item['target_price']} | Max Float ≤ {item['max_float']}]")
    page = await browser.new_page()
    await page.context.clear_cookies()

    success = False
    price, fval = None, None

    for attempt in range(3):
        try:
            await page.goto(item["url"], wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(random.uniform(3.0, 5.0))

            price = await extract_price(page)
            fval = await extract_float(page)

            if price is not None and fval is not None:
                success = True
                break
            else:
                print(f"🔁 Retry {attempt+1} for {item['name']} ...")
                await asyncio.sleep(random.uniform(2.0, 4.0))

        except Exception as e:
            print(f"❌ Attempt {attempt+1} failed for {item['name']}: {e}")
            await asyncio.sleep(3)

    await page.close()

    if not success:
        print(f"⚠️ Could not extract full data for {item['name']}\n")
        return

    print(f"💲 Price: ${price:.2f} | 🧮 Float: {fval:.5f}")

    # --- Check alert conditions --- #
    if price <= item["target_price"] and fval <= item["max_float"]:
        sig = f"{price:.2f}-{fval:.5f}"
        if item["url"] not in seen_items or seen_items[item["url"]] != sig:
            msg = (
                f"💰 {item['name']} ALERT!\n"
                f"Price: ${price:.2f}\n"
                f"Float: {fval:.5f}\n"
                f"{item['url']}"
            )
            await send_telegram_message(bot, msg)
            seen_items[item["url"]] = sig
            with open(SEEN_FILE, "w") as f:
                json.dump(seen_items, f, indent=2)
        else:
            print("🟡 Already alerted for this price/float — skipping duplicate.\n")
    else:
        print("⏫ No alert (conditions not met).\n")

# --- Main Loop --- #
async def main():
    print("🚀 HaloSkins Float Watcher (multi-item, deduplicated) started!\n")
    bot = Bot(token=TELEGRAM_TOKEN)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=HEADLESS)

        while True:
            print(f"🕒 Iteration started at {datetime.datetime.now()}")
            for item in WATCH_ITEMS:
                try:
                    await check_item(bot, browser, item)
                    await asyncio.sleep(random.uniform(1.0, 2.0))
                except Exception as e:
                    print(f"❌ Error checking {item['name']}: {e}")

            print(f"⏳ Waiting {CHECK_INTERVAL}s before next check...\n")
            await asyncio.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    asyncio.run(main())
