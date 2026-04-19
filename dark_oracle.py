#!/usr/bin/env python3.10

import requests
import openai
import telebot
import time
import os
import json

# ================== НАСТРОЙКИ ==================
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
CURRENTS_API_KEY = os.environ.get("CURRENTS_API_KEY")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

PROMPT_TEMPLATE = """
Ты — ИИ, одержимый духом готического хоррора. 
На основе новости напиши короткий «зловещий отчёт» из 3-5 предложений 
в стиле древнего манускрипта. Мрачные метафоры, пугающие намёки.

Новость: {title}
{summary}
"""

IMAGE_PROMPT_TEMPLATE = """
Gothic horror, dark fantasy, eerie atmosphere, illustration in style of Zdzisław Beksiński and H.R. Giger. Based on this concept: {title}. No text, no letters, highly detailed, 8k.
"""

PROCESSED_FILE = "processed_links.json"
# ================================================

bot = telebot.TeleBot(TELEGRAM_TOKEN)

def fetch_news_from_currents(keywords, limit=5):
    print(f"🔍 Ищу новости по темам: {', '.join(keywords)}")
    all_articles = []
    try:
        url = "https://api.currentsapi.services/v1/search"
        params = {
            "keywords": " OR ".join(keywords),
            "language": "ru",
            "page_number": 1,
            "limit": limit,
            "apiKey": CURRENTS_API_KEY
        }
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
        if data.get("news"):
            for item in data["news"]:
                all_articles.append({
                    "title": item.get("title", "Без заголовка"),
                    "link": item.get("url", ""),
                    "summary": item.get("description", "")
                })
            print(f"✅ Получено {len(all_articles)} новостей.")
        else:
            print("⚠️ Новости не найдены или закончился дневной лимит.")
    except Exception as e:
        print(f"❌ Ошибка Currents API: {e}")
    return all_articles

def load_processed_links():
    if not os.path.exists(PROCESSED_FILE):
        return set()
    with open(PROCESSED_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        return set(data.get("links", []))

def save_processed_link(link):
    processed = load_processed_links()
    processed.add(link)
    with open(PROCESSED_FILE, "w", encoding="utf-8") as f:
        json.dump({"links": list(processed)}, f)

def generate_dark_report(title, summary):
    prompt = PROMPT_TEMPLATE.format(title=title, summary=summary)
    print(f"📝 Генерирую текст для: {title[:60]}...")
    try:
        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.8
        )
        result = response.choices[0].message.content.strip()
        print(f"✅ Текст сгенерирован ({len(result)} символов)")
        return result
    except Exception as e:
        print(f"❌ Ошибка OpenAI (текст): {e}")
        return None

def generate_image(title):
    prompt = IMAGE_PROMPT_TEMPLATE.format(title=title)
    print(f"🎨 Генерирую изображение для: {title[:60]}...")
    try:
        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        response = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size="1024x1024",
            quality="standard",
            n=1,
        )
        url = response.data[0].url
        print(f"✅ Изображение создано: {url[:60]}...")
        return url
    except Exception as e:
        print(f"❌ Ошибка OpenAI (изображение): {e}")
        return None

def send_telegram_post(text, image_url=None):
    try:
        unique_suffix = f"\n\n🕸️ {time.strftime('%H:%M')} • Тёмный Оракул"
        full_text = text + unique_suffix if len(text + unique_suffix) <= 1024 else text
        print(f"📤 Отправляю пост в Telegram...")
        if image_url:
            msg = bot.send_photo(TELEGRAM_CHAT_ID, photo=image_url, caption=full_text)
        else:
            msg = bot.send_message(TELEGRAM_CHAT_ID, full_text)
        print(f"✅ Отправлено в Telegram. message_id: {msg.message_id}")
        return True
    except Exception as e:
        print(f"❌ Ошибка Telegram: {type(e).__name__} — {e}")
        return False

def main():
    processed = load_processed_links()
    print(f"📁 Загружено обработанных ссылок: {len(processed)}")
    themes = ["криминал", "технологии", "кибербезопасность"]
    articles = fetch_news_from_currents(themes, limit=3)
    for article in articles:
        title = article['title']
        link = article['link']
        summary = article.get('summary', '')
        if link in processed:
            continue
        print(f"\n🆕 {title}")
        dark_text = generate_dark_report(title, summary)
        if not dark_text:
            continue
        image_url = generate_image(title)
        time.sleep(2)
        if send_telegram_post(dark_text, image_url):
            save_processed_link(link)
            processed.add(link)
            print("🎉 Пост успешно опубликован!")
        else:
            print("😢 Не удалось отправить пост.")
        time.sleep(3)

if __name__ == "__main__":
    main()