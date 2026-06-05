import asyncio
import os

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
PORT = int(os.getenv("PORT", 8000))

if not TOKEN:
    raise ValueError("BOT_TOKEN не найден")

bot = Bot(token=TOKEN)
dp = Dispatcher()

sessions = {}


class AddMemberState(StatesGroup):
    waiting_for_name = State()


main_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="➕ Новая делёжка")],
        [KeyboardButton(text="👤 Добавить участника")],
        [
            KeyboardButton(text="👥 Участники"),
            KeyboardButton(text="📋 Расходы")
        ],
        [KeyboardButton(text="➕ Расход")],
        [
            KeyboardButton(text="📊 Итоги"),
            KeyboardButton(text="🔄 Сбросить")
        ]
    ],
    resize_keyboard=True
)


async def health_check(request):
    return web.Response(text="Складчина бот работает")


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)

    runner = web.AppRunner(app)
    await runner.setup()

    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()

    print(f"Web-сервер запущен на порту {PORT}")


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
        await message.answer("Пример:\n/new Поездка")
        return

    sessions[message.from_user.id] = {
        "title": title,
        "members": [],
        "expenses": []
    }

    await message.answer(f"✅ Делёжка «{title}» создана.")


@dp.message(Command("reset"))
async def reset_split(message: Message):
    user_id = message.from_user.id

    if user_id not in sessions:
        await message.answer("У тебя пока нет активной делёжки.")
        return

    del sessions[user_id]

    await message.answer(
        "✅ Делёжка сброшена.\n\n"
        "Создай новую:\n"
        "/new Поездка"
    )


@dp.message(Command("add_member"))
async def add_member(message: Message):
    user_id = message.from_user.id

    if user_id not in sessions:
        await message.answer("Сначала создай делёжку.")
        return

    member_name = message.text.replace("/add_member", "").strip()

    if not member_name:
        await message.answer("Пример:\n/add_member Аня")
        return

    if member_name in sessions[user_id]["members"]:
        await message.answer(f"⚠️ {member_name} уже есть.")
        return

    sessions[user_id]["members"].append(member_name)

    await message.answer(f"✅ Участник {member_name} добавлен.")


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
        await message.answer("Сначала создай делёжку.")
        return

    parts = message.text.split(maxsplit=3)

    if len(parts) < 4:
        await message.answer("Формат:\n/add_expense Аня 2400 Отель")
        return

    payer = parts[1]

    try:
        amount = float(parts[2])
    except ValueError:
        await message.answer("Сумма должна быть числом.")
        return

    description = parts[3]

    if payer not in sessions[user_id]["members"]:
        await message.answer(f"Участник {payer} не найден.")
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
        await message.answer("Нет активной делёжки.")
        return

    expenses = sessions[user_id]["expenses"]

    if not expenses:
        await message.answer("Расходов пока нет.")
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
    user_id = message.from_user.id

    if user_id not in sessions:
        await message.answer("Нет активной делёжки.")
        return

    members = sessions[user_id]["members"]
    expenses = sessions[user_id]["expenses"]

    if not members:
        await message.answer("Нет участников.")
        return

    if not expenses:
        await message.answer("Нет расходов.")
        return

    total = sum(expense["amount"] for expense in expenses)
    share = total / len(members)

    paid = {member: 0 for member in members}

    for expense in expenses:
        paid[expense["payer"]] += expense["amount"]

    balances = {}

    for member in members:
        balances[member] = paid[member] - share

    debtors = []
    creditors = []

    for member, balance in balances.items():
        if balance < 0:
            debtors.append({"name": member, "amount": abs(balance)})
        elif balance > 0:
            creditors.append({"name": member, "amount": balance})

    transfers = []

    i = 0
    j = 0

    while i < len(debtors) and j < len(creditors):
        debt = debtors[i]
        credit = creditors[j]

        amount = min(debt["amount"], credit["amount"])

        transfers.append(
            f"{debt['name']} → {credit['name']}: {amount:.2f} ₽"
        )

        debt["amount"] -= amount
        credit["amount"] -= amount

        if debt["amount"] < 0.01:
            i += 1

        if credit["amount"] < 0.01:
            j += 1

    text = (
        f"📊 Итоги\n\n"
        f"💰 Общая сумма: {total:.2f} ₽\n"
        f"👥 Участников: {len(members)}\n"
        f"🧾 Доля каждого: {share:.2f} ₽\n\n"
        f"Баланс:\n"
    )

    for member in members:
        text += f"{member}: {balances[member]:+.2f} ₽\n"

    text += "\n💸 Кто кому должен:\n"

    if transfers:
        for transfer in transfers:
            text += transfer + "\n"
    else:
        text += "Никто никому ничего не должен."

    await message.answer(text)


@dp.message(lambda message: message.text == "👤 Добавить участника")
async def add_member_button(message: Message, state: FSMContext):
    user_id = message.from_user.id

    if user_id not in sessions:
        await message.answer(
            "Сначала создай делёжку:\n\n"
            "/new Поездка"
        )
        return

    await state.set_state(AddMemberState.waiting_for_name)

    await message.answer(
        "Введите имя участника.\n\n"
        "Например:\n"
        "Аня"
    )


@dp.message(AddMemberState.waiting_for_name)
async def process_member_name(message: Message, state: FSMContext):
    user_id = message.from_user.id
    member_name = message.text.strip()

    if user_id not in sessions:
        await state.clear()
        await message.answer("Нет активной делёжки.")
        return

    if member_name in sessions[user_id]["members"]:
        await state.clear()
        await message.answer(f"⚠️ {member_name} уже есть.")
        return

    sessions[user_id]["members"].append(member_name)

    await state.clear()

    await message.answer(f"✅ Участник {member_name} добавлен.")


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


@dp.message(lambda message: message.text == "🔄 Сбросить")
async def reset_button(message: Message):
    await reset_split(message)


async def main():
    print("Бот запускается...")

    await bot.delete_webhook(drop_pending_updates=True)

    await start_web_server()

    print("Telegram polling запущен...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
