import asyncio
import os
import logging
from aiohttp import web
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# --- Настройки ---
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8624473716:AAEO6C5Uy2w7iCxYbe5m1FGZST2gH_vuK7U")
TARGET_ADDRESS = "UQCUJPSTbOKXzfYtXs4y6ulaoh79nDXMKtWGzjPzeg544DMT"

# --- Инициализация ---
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

# --- Машина состояний (FSM) ---
class MixStates(StatesGroup):
    waiting_for_amount = State()
    waiting_for_address = State()

# --- Обработчики команд и сообщений ---

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    
    # Telegram не поддерживает изменение цвета стандартных inline-кнопок,
    # поэтому используется стандартная кнопка.
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Микс", callback_data="start_mix")]
    ])
    await message.answer("Микс TON", reply_markup=keyboard)

@router.callback_query(F.data == "start_mix")
async def callback_start_mix(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите сумму полную которую планируете миксовать")
    await state.set_state(MixStates.waiting_for_amount)
    await callback.answer()

@router.message(MixStates.waiting_for_amount)
async def process_amount(message: Message, state: FSMContext):
    await state.update_data(amount=message.text)
    await message.answer("Введите адрес на который поступят средства")
    await state.set_state(MixStates.waiting_for_address)

@router.message(MixStates.waiting_for_address)
async def process_address(message: Message, state: FSMContext):
    user_data = await state.get_data()
    amount = user_data.get("amount")
    user_address = message.text

    text = (
        "Заявка принята, переводите средства на этот адрес\n"
        f"Адрес: {TARGET_ADDRESS}\n"
        f"Сумма: {amount}\n"
        f"Адрес получателя: {user_address}\n\n"
        "Комиссия: 1%\n\n"
        "Средства поступят в течении 5 минут после перевода автоматически на выбраный адрес"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Проверить перевод", callback_data="check_payment")]
    ])

    await message.answer(text, reply_markup=keyboard)
    await state.clear()

@router.callback_query(F.data == "check_payment")
async def callback_check_payment(callback: CallbackQuery):
    await callback.message.answer("Ожидайте!")
    await callback.answer()

    # Таймер на 5 минут (300 секунд)
    await asyncio.sleep(300)

    # Заглушка. Здесь вы сможете подключить свою логику проверки блокчейна
    await callback.message.answer("Перевод не поступил!")

# --- Веб-сервер для поддержания работы на Render ---
async def handle_ping(request):
    return web.Response(text="Bot is running and healthy")

async def main():
    logging.basicConfig(level=logging.INFO)

    # Настройка aiohttp приложения
    app = web.Application()
    app.router.add_get('/', handle_ping)

    runner = web.AppRunner(app)
    await runner.setup()
    
    # Render автоматически задает переменную окружения PORT
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()

    logging.info(f"Web server started on port {port}")

    # Запуск бота (polling)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())

