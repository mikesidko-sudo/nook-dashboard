import datetime
import re
import urllib.request
import json
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

# === НАЛАШТУВАННЯ ===
TG_CHANNEL = "newsgrpua"  # Наприклад: "suspilnenews" (без @)
CITY_NAME = "Павлоград"
LAT, LON = 48.5343, 35.8709     # Координати Павлограда
WIDTH, HEIGHT = 600, 800

def get_weather():
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={LAT}&longitude={LON}&current=temperature_2m,weather_code&timezone=Europe%2FKyiv"
        )
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        temp = round(data["current"]["temperature_2m"])
        code = data["current"]["weather_code"]
        codes = {
            0: "Ясно", 1: "Переважно ясно", 2: "Мінлива хмарність", 3: "Хмарно",
            45: "Туман", 48: "Паморозь", 51: "Мряка", 53: "Мряка", 55: "Сильна мряка",
            61: "Невеликий дощ", 63: "Дощ", 65: "Сильний дощ",
            71: "Невеликий сніг", 73: "Сніг", 75: "Сильний сніг",
            80: "Злива", 85: "Снігопад", 95: "Гроза"
        }
        return f"{'+' if temp > 0 else ''}{temp}°C", codes.get(code, "Хмарно")
    except Exception:
        return "--°C", "Немає даних"

def get_tg_news(channel, limit=4):
    try:
        url = f"https://t.me/s/{channel}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        # Витягуємо текст повідомлень
        matches = re.findall(r'<div class="tgme_widget_message_text[^>]*>(.*?)</div>', html, re.S)
        news = []
        for m in reversed(matches):
            text = re.sub(r'<br\s*/?>', ' ', m)
            text = re.sub(r'<[^>]+>', '', text)
            text = text.replace('&quot;', '"').replace('&amp;', '&').replace('&#39;', "'").replace('&nbsp;', ' ')
            text = ' '.join(text.split())
            if len(text) > 15:
                if len(text) > 95:
                    text = text[:92].rsplit(' ', 1)[0] + "..."
                news.append(text)
            if len(news) >= limit:
                break
        return news if news else ["Немає свіжих повідомлень"]
    except Exception:
        return ["Не вдалося завантажити новини"]

def wrap_text(text, font, max_width, draw):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=font) <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def main():
    img = Image.new("L", (WIDTH, HEIGHT), 255)  # Чорно-білий режим (відтінки сірого)
    draw = ImageDraw.Draw(img)

    # Стандартні шрифти Ubuntu (доступні в GitHub Actions)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    font_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

    f_time = ImageFont.truetype(font_bold, 118)
    f_date = ImageFont.truetype(font_path, 30)
    f_temp = ImageFont.truetype(font_bold, 72)
    f_desc = ImageFont.truetype(font_path, 28)
    f_head = ImageFont.truetype(font_bold, 28)
    f_news = ImageFont.truetype(font_path, 24)
    f_foot = ImageFont.truetype(font_path, 18)

    now = datetime.datetime.now(ZoneInfo("Europe/Kyiv"))
    time_str = now.strftime("%H:%M")
    days = ["Понеділок", "Вівторок", "Середа", "Четвер", "П'ятниця", "Субота", "Неділя"]
    months = ["", "січня", "лютого", "березня", "квітня", "травня", "червня",
              "липня", "серпня", "вересня", "жовтня", "листопада", "грудня"]
    date_str = f"{days[now.weekday()]}, {now.day} {months[now.month]}"

    # Годинник і дата
    tw = draw.textlength(time_str, font=f_time)
    draw.text(((WIDTH - tw) / 2, 35), time_str, fill=0, font=f_time)
    dw = draw.textlength(date_str, font=f_date)
    draw.text(((WIDTH - dw) / 2, 175), date_str, fill=40, font=f_date)

    # Лінія розділювач
    draw.line([(40, 230), (WIDTH - 40, 230)], fill=0, width=3)

    # Погода
    temp_str, cond_str = get_weather()
    draw.text((45, 255), CITY_NAME, fill=40, font=f_desc)
    draw.text((45, 295), temp_str, fill=0, font=f_temp)
    draw.text((280, 315), cond_str, fill=0, font=f_desc)

    # Лінія розділювач
    draw.line([(40, 400), (WIDTH - 40, 400)], fill=0, width=3)

    # Новини
    draw.text((45, 420), f"НОВИНИ · @{TG_CHANNEL}", fill=0, font=f_head)
    news_items = get_tg_news(TG_CHANNEL, limit=4)
    y = 470
    for item in news_items:
        lines = wrap_text(f"• {item}", f_news, WIDTH - 90, draw)
        for line in lines[:2]:  # Макс 2 рядки на новину
            draw.text((45, y), line, fill=0, font=f_news)
            y += 30
        y += 14
        if y > HEIGHT - 60:
            break

    # Підпис знизу
    foot = f"Оновлено: {now.strftime('%H:%M')}"
    fw = draw.textlength(foot, font=f_foot)
    draw.text(((WIDTH - fw) / 2, HEIGHT - 35), foot, fill=90, font=f_foot)

    img.save("dashboard.png")

if __name__ == "__main__":
    main()
