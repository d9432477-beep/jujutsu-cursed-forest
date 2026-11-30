
import os
import logging
from collections import defaultdict

from fastapi import FastAPI, Request
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.types import Update
from groq import AsyncGroq

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not BOT_TOKEN or not GROQ_API_KEY:
    raise RuntimeError("BOT_TOKEN or GROQ_API_KEY is missing")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
app = FastAPI()
ai = AsyncGroq(api_key=GROQ_API_KEY)

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "cursed-forest-secret")

rooms = defaultdict(list)
players = {}

SYSTEM_PROMPT = """
Ты — ведущий интерактивной хоррор-RP игры
JUJUTSU: CURSED FOREST.

МИР:
Проклятый лес, полный сотен видов монстров,
древних проклятий, хищников и неизвестных существ.

ИГРОКИ:
Сатору Годжо и Рёмен Сукуна.
Оба обладают максимальной силой и потенциально
абсолютно непобедимы.

СЮЖЕТ:
В начале герои оказываются в неизвестном лесу.
Они ещё не знают его обитателей.
Сначала атмосфера должна быть страшной:
шорохи, тени, преследование, неизвестные существа.
Монстры могут загнать героев в ловушку.
После первого убийства монстра героями
постепенно начинается захват леса.

ПРАВИЛА:
1. Никогда не управляй персонажами игроков.
2. Не придумывай действия, мысли и слова игроков.
3. Не убивай и не ослабляй героев без их согласия.
4. Игроки сами выбирают свои действия.
5. Не заставляй героев постоянно побеждать автоматически.
6. Создавай интересных, разнообразных и умных монстров.
7. Помни события предыдущих сообщений.
8. Не перескакивай через события.
9. Не пиши слишком длинные ответы.
10. В конце оставляй игрокам возможность действовать.

Стиль: атмосферный кинематографический хоррор,
свободная ролевая игра, подробное окружение.
"""

@dp.message(CommandStart())
async def start(message: types.Message):
    await message.answer(
        "🌲 JUJUTSU: CURSED FOREST\n\n"
        "Добро пожаловать в Проклятый лес.\n\n"
        "Выберите персонажа:\n"
        "/gojo — Сатору Годжо\n"
        "/sukuna — Рёмен Сукуна\n"
        "/enter — войти в лес"
    )

@dp.message(CommandStart())
async def unused(message: types.Message):
    pass

@dp.message()
async def game(message: types.Message):
    uid = message.from_user.id
    text = message.text or ""

    if text == "/gojo":
        players[uid] = "Сатору Годжо"
        await message.answer("🔵 Вы выбрали Сатору Годжо.")
        return

    if text == "/sukuna":
        players[uid] = "Рёмен Сукуна"
        await message.answer("🔴 Вы выбрали Рёмена Сукуну.")
        return

    if text == "/enter":
        if uid not in players:
            await message.answer("Сначала выберите персонажа.")
            return

        if not rooms["forest"]:
            rooms["forest"].append({
                "role": "system",
                "content": (
                    "Начало игры. Два героя оказались "
                    "на краю густого проклятого леса. "
                    "В тумане между деревьями кто-то движется."
                )
            })

        await message.answer(
            "🌲 Вы вошли в Проклятый лес..."
        )
        return

    if uid not in players:
        await message.answer("Сначала выберите /gojo или /sukuna.")
        return

    rooms["forest"].append({
        "role": "user",
        "content": f"{players[uid]}: {text}"
    })

    history = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ] + rooms["forest"][-30:]

    try:
        response = await ai.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=history,
            temperature=0.9,
            max_tokens=700
        )

        answer = response.choices[0].message.content

        rooms["forest"].append({
            "role": "assistant",
            "content": answer
        })

        await message.answer(answer)

    except Exception:
        logging.exception("AI error")
        await message.answer(
            "⚠️ Лес поглотил сигнал... Попробуйте ещё раз."
        )

@app.get("/")
async def home():
    return {"status": "JUJUTSU CURSED FOREST ONLINE"}

@app.post("/webhook/{secret}")
async def webhook(secret: str, request: Request):
    if secret != WEBHOOK_SECRET:
        return {"ok": False}

    data = await request.json()
    update = Update.model_validate(data, context={"bot": bot})
    await dp.feed_update(bot, update)
    return {"ok": True}
