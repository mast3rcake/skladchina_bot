import asyncio
import os

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("BOT_TOKEN не найден")

bot = Bot(token=TOKEN)
dp = Dispatcher()

sessions = {}

main_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Новая делёжка")],
        [
            KeyboardButton(text="👥 Участники"),
            KeyboardButton(text="📋 Расходы")
        ],
        [KeyboardButton(text="➕ Расход")],
        [KeyboardButton(text="📊 Итоги")]
    ],
    resize_keyboard=True
)


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "👋 Привет!\n\n"
        "Я Складчина.\n"
        "Помогу разделить расходы между друзьями.",
        reply_markup=main_keyboard
    )


@dp.message(Command("new"))
async def create_split(message: Message):
    title = message.text.replace("/new", "").strip()

    if not title:
        await message.answer(
            "Пример:\n"
            "/new Поездка"
        )
        return

    sessions[message.from_user.id] = {
        "title": title,
        "members": [],
        "expenses": []
    }

    await message.answer(
        f"✅ Делёжка «{title}» создана."
    )


@dp.message(Command("add_member"))
async def add_member(message: Message):
    user_id = message.from_user.id

    if user_id not in sessions:
        await message.answer("Сначала создай делёжку.")
        return

    member_name = message.text.replace("/add_member", "").strip()

    if not member_name:
        await message.answer(
            "Пример:\n"
            "/add_member Аня"
        )
        return

    if member_name in sessions[user_id]["members"]:
        await message.answer(
            f"⚠️ {member_name} уже есть."
        )
        return

    sessions[user_id]["members"].append(member_name)

    await message.answer(
        f"✅ Участник {member_name} добавлен."
    )


@dp.message(Command("members"))
async def show_members(message: Message):
    user_id = message.from_user.id

    if user_id not in sessions:
        await message.answer("Нет активной делёжки.")
        return

    members = sessions[user_id]["members"]

    if not members:
        await message.answer("Участников пока нет.")
        return

    text = "👥 Участники:\n\n"

    for i, member in enumerate(members, start=1):
        text += f"{i}. {member}\n"

    await message.answer(text)


@dp.message(Command("add_expense"))
async def add_expense(message: Message):
    user_id = message.from_user.id

    if user_id not in sessions:
        await message.answer(
            "Сначала создай делёжку."
        )
        return

    parts = message.text.split(maxsplit=3)

    if len(parts) < 4:
        await message.answer(
            "Формат:\n"
            "/add_expense Аня 2400 Отель"
        )
        return

    payer = parts[1]

    try:
        amount = float(parts[2])
    except ValueError:
        await message.answer(
            "Сумма должна быть числом."
        )
        return

    description = parts[3]

    if payer not in sessions[user_id]["members"]:
        await message.answer(
            f"Участник {payer} не найден."
        )
        return

    sessions[user_id]["expenses"].append({
        "payer": payer,
        "amount": amount,
        "description": description
    })

    await message.answer(
        f"✅ Расход добавлен\n\n"
        f"{payer} — {amount:.2f} ₽\n"
        f"{description}"
    )


@dp.message(Command("expenses"))
async def show_expenses(message: Message):
    user_id = message.from_user.id

    if user_id not in sessions:
        await message.answer(
            "Нет активной делёжки."
        )
        return

    expenses = sessions[user_id]["expenses"]

    if not expenses:
        await message.answer(
            "Расходов пока нет."
        )
        return

    text = "📋 Расходы:\n\n"
    total = 0

    for i, expense in enumerate(expenses, start=1):
        text += (
            f"{i}. "
            f"{expense['payer']} — "
            f"{expense['amount']:.2f} ₽ — "
            f"{expense['description']}\n"
        )
        total += expense["amount"]

    text += f"\n💰 Общая сумма: {total:.2f} ₽"

    await message.answer(text)


@dp.message(Command("summary"))
async def summary(message: Message):
    await message.answer(
        "📊 Итоги работают.\n"
        "Следующим шагом вернём полный расчёт."
    )


@dp.message(lambda message: message.text == "👥 Участники")
async def members_button(message: Message):
    await show_members(message)


@dp.message(lambda message: message.text == "📋 Расходы")
async def expenses_button(message: Message):
    await show_expenses(message)


@dp.message(lambda message: message.text == "📊 Итоги")
async def summary_button(message: Message):
    await summary(message)


@dp.message(lambda message: message.text == "➕ Новая делёжка")
async def new_button(message: Message):
    await message.answer(
        "Создай новую делёжку:\n\n"
        "/new Поездка"
    )


@dp.message(lambda message: message.text == "➕ Расход")
async def expense_button(message: Message):
    await message.answer(
        "Добавь расход:\n\n"
        "/add_expense Аня 2400 Отель"
    )


async def main():
    print("Бот запущен...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
