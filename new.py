# bot_freefire_shop.py
# Полный код Telegram-бота для покупки/продажи алмазов и аккаунтов Free Fire
# Поддержка русского и таджикского языков
# В одном файле, все функции работают
# Использует aiogram 3.x
# Установка: pip install aiogram

import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile

# ------------------ НАСТРОЙКИ ------------------
TOKEN = "8369073573:AAElqcTgwYU_PxUeQbsL1zDIM-I82BL_LSQ"  # Замени на свой токен бота от BotFather
ADMIN_ID = 7062797542  # Твой Telegram ID для уведомлений
PHOTO_PATH = "2.jpg"  # Путь к фото для старта (загрузи фото в папку с кодом)

# Карты для оплаты
PAYMENT_CARDS = {
    "Dushanbe City": "+992985313205",
    "Visa": "+992985846905"
}

# Время обработки
PROCESS_TIME = "5-20 минут"

# Опции алмазов с ценами в сомони (TJS, обозначено как 'см')
DIAMOND_OPTIONS = {
    "105+90💎": "10см",
    "310+20💎": "25см",
    "520+30💎": "40см",
    "1060+60💎": "90см",
    "2180+218💎": "200см",
    "ВАУЧЕР НЕДЕЛЯ 450💎": "15см",
    "ВАУЧЕР МЕСЯЦ 2600💎": "110см"
}

# Хранилище данных (в памяти, для простоты)
user_data = {}  # {user_id: {"lang": "ru", "name": "", "phone": "", "game_id": ""}}
accounts_for_sale = []  # [{"seller_id": user_id, "photos": [photo_ids], "info": "description", "price": "100см", "phone": "phone"}]

# ------------------ СОСТОЯНИЯ (FSM) ------------------
class LanguageSelect(StatesGroup):
    selecting = State()

class BuyDiamonds(StatesGroup):
    choosing_option = State()
    entering_game_id = State()
    confirming = State()
    sending_receipt = State()

class SellAccount(StatesGroup):
    sending_photos = State()
    entering_info = State()
    entering_price = State()
    entering_phone = State()

class BuyAccount(StatesGroup):
    entering_price = State()

class ProfileEdit(StatesGroup):
    editing_name = State()
    editing_phone = State()
    editing_game_id = State()

# ------------------ КЛАВИАТУРЫ НА ДВУХ ЯЗЫКАХ ------------------
def get_language_keyboard():
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Русский 🇷🇺")],
            [KeyboardButton(text="Тоҷикӣ 🇹🇯")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    return kb

def get_main_menu(lang="ru"):
    if lang == "tj":
        buttons = [
            KeyboardButton(text="Хариди алмазҳо 💎"),
            KeyboardButton(text="Хариди ҳисоб"),
            KeyboardButton(text="Фурӯши ҳисоб"),
            KeyboardButton(text="Профили ман"),
        ]
    else:
        buttons = [
            KeyboardButton(text="Купить алмазы 💎"),
            KeyboardButton(text="Купить аккаунт"),
            KeyboardButton(text="Продать аккаунт"),
            KeyboardButton(text="Мой профиль"),
        ]
    kb = ReplyKeyboardMarkup(
        keyboard=[[buttons[0], buttons[1]], [buttons[2], buttons[3]]],
        resize_keyboard=True
    )
    return kb

def get_diamond_options_keyboard(lang="ru"):
    options = list(DIAMOND_OPTIONS.keys())
    if lang == "tj":
        back_text = "← Бозгашт"
    else:
        back_text = "← Назад"
    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=opt)] for opt in options] + [[KeyboardButton(text=back_text)]],
        resize_keyboard=True
    )
    return kb

def get_confirm_keyboard(lang="ru"):
    if lang == "tj":
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Тасдиқ кардан ✅", callback_data="confirm_order")]
        ])
    else:
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Подтвердить ✅", callback_data="confirm_order")]
        ])

def get_profile_keyboard(lang="ru"):
    if lang == "tj":
        edit_text = "Таҳрир кардан ✏️"
        back_text = "← Бозгашт"
    else:
        edit_text = "Редактировать ✏️"
        back_text = "← Назад"
    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=edit_text)], [KeyboardButton(text=back_text)]],
        resize_keyboard=True
    )
    return kb

def get_back_keyboard(lang="ru"):
    if lang == "tj":
        back_text = "← Бозгашт"
    else:
        back_text = "← Назад"
    kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=back_text)]], resize_keyboard=True)
    return kb

# ------------------ БОТ И ДИСПЕТЧЕР ------------------
logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# ------------------ ХЭНДЛЕРЫ ------------------
@dp.message(CommandStart())
async def start_command(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if user_id not in user_data:
        user_data[user_id] = {"lang": "ru", "name": "", "phone": "", "game_id": ""}

    # Отправка фото и приветствия
    photo = FSInputFile(PHOTO_PATH)
    await bot.send_photo(
        chat_id=message.chat.id,
        photo=photo,
        caption="Здравствуйте! Это бот для заказа алмазов, покупки и продажи аккаунтов Free Fire."
    )

    # Выбор языка
    await message.answer("Выберите язык / Забонро интихоб кунед:", reply_markup=get_language_keyboard())
    await state.set_state(LanguageSelect.selecting)

@dp.message(Command("language"))
async def language_command(message: types.Message, state: FSMContext):
    await message.answer("Выберите язык / Забонро интихоб кунед:", reply_markup=get_language_keyboard())
    await state.set_state(LanguageSelect.selecting)

@dp.message(LanguageSelect.selecting)
async def process_language_selection(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    text = message.text.strip()
    if "Русский" in text or "русский" in text:
        user_data[user_id]["lang"] = "ru"
        await message.answer("Язык установлен: Русский 🇷🇺", reply_markup=get_main_menu("ru"))
    elif "Тоҷикӣ" in text or "тоҷикӣ" in text:
        user_data[user_id]["lang"] = "tj"
        await message.answer("Забон муқаррар шуд: Тоҷикӣ 🇹🇯", reply_markup=get_main_menu("tj"))
    else:
        await message.answer("Пожалуйста, выберите из предложенных / Илтимос, аз пешниҳодшуда интихоб кунед.")
        return
    await state.clear()

@dp.message(F.text.in_(["Купить алмазы 💎", "Хариди алмазҳо 💎"]))
async def buy_diamonds_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    text = "Выберите пакет алмазов:" if lang == "ru" else "Бастаи алмазҳоро интихоб кунед:"
    await message.answer(text, reply_markup=get_diamond_options_keyboard(lang))
    await state.set_state(BuyDiamonds.choosing_option)

@dp.message(BuyDiamonds.choosing_option)
async def process_diamond_option(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    option = message.text.strip()
    if option in ["← Назад", "← Бозгашт"]:
        await state.clear()
        await message.answer("Главное меню / Менюи асосӣ", reply_markup=get_main_menu(lang))
        return
    if option not in DIAMOND_OPTIONS:
        await message.answer("Неверный выбор. Попробуйте снова." if lang == "ru" else "Интихоби нодуруст. Боз кӯшиш кунед.")
        return

    price = DIAMOND_OPTIONS[option]
    await state.update_data(selected_option=option, price=price)

    text = f"Ваш выбор: {option}\nЦена: {price}\n\nВведите ID игрока для отправки алмазов:" if lang == "ru" else f"Интихоби шумо: {option}\nНарх: {price}\n\nID-и бозигарро барои фиристодани алмазҳо ворид кунед:"
    await message.answer(text)
    await state.set_state(BuyDiamonds.entering_game_id)

@dp.message(BuyDiamonds.entering_game_id)
async def process_game_id(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    game_id = message.text.strip()
    await state.update_data(game_id=game_id)

    data = await state.get_data()
    option = data["selected_option"]
    price = data["price"]

    text_ru = (
        f"Ваш выбор: {option}\nЦена: {price}\nID: {game_id}\n\n"
        f"Оплатите на одну из карт в течение {PROCESS_TIME}:\n"
        f"Dushanbe City: {PAYMENT_CARDS['Dushanbe City']}\n"
        f"Visa: {PAYMENT_CARDS['Visa']}\n\n"
        "После оплаты нажмите 'Подтвердить' и отправьте чек."
    )
    text_tj = (
        f"Интихоби шумо: {option}\nНарх: {price}\nID: {game_id}\n\n"
        f"Дар муддати {PROCESS_TIME} ба яке аз кортҳо пардохт кунед:\n"
        f"Dushanbe City: {PAYMENT_CARDS['Dushanbe City']}\n"
        f"Visa: {PAYMENT_CARDS['Visa']}\n\n"
        "Пас аз пардохт 'Тасдиқ кардан'-ро пахш кунед ва чекро фиристед."
    )
    await message.answer(text_ru if lang == "ru" else text_tj, reply_markup=get_confirm_keyboard(lang))
    await state.set_state(BuyDiamonds.confirming)

@dp.callback_query(F.data == "confirm_order", BuyDiamonds.confirming)
async def confirm_order_callback(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    text = "✅ Заказ подтвержден! Отправьте чек оплаты." if lang == "ru" else "✅ Фармоиш тасдиқ шуд! Чеки пардохтро фиристед."
    await callback.message.edit_text(text)
    await callback.answer()
    await state.set_state(BuyDiamonds.sending_receipt)

@dp.message(BuyDiamonds.sending_receipt)
async def process_receipt(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    if not message.photo:
        await message.answer("Пожалуйста, отправьте фото чека." if lang == "ru" else "Илтимос, сурати чекро фиристед.")
        return

    data = await state.get_data()
    option = data["selected_option"]
    price = data["price"]
    game_id = data["game_id"]

    # Отправка админу
    admin_text = (
        f"Новый заказ от пользователя {user_id}:\n"
        f"Алмазы: {option}\nЦена: {price}\nID: {game_id}\n"
        f"Чек:"
    )
    await bot.send_message(ADMIN_ID, admin_text)
    await bot.send_photo(ADMIN_ID, message.photo[-1].file_id)

    text = f"Чек получен! Обрабатываем в {PROCESS_TIME}. Скоро отправим алмазы." if lang == "ru" else f"Чек гирифта шуд! Дар {PROCESS_TIME} коркард мекунем. Ба зудӣ алмазҳоро мефиристем."
    await message.answer(text, reply_markup=get_main_menu(lang))
    await state.clear()

@dp.message(F.text.in_(["Продать аккаунт", "Фурӯши ҳисоб"]))
async def sell_account_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    text = "Отправьте фото аккаунта (можно несколько)." if lang == "ru" else "Суратҳои ҳисобро фиристед (метавонед чандто)."
    await message.answer(text, reply_markup=get_back_keyboard(lang))
    await state.set_state(SellAccount.sending_photos)
    await state.update_data(photos=[])

@dp.message(SellAccount.sending_photos)
async def process_sell_photos(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    if message.text in ["← Назад", "← Бозгашт"]:
        await state.clear()
        await message.answer("Главное меню / Менюи асосӣ", reply_markup=get_main_menu(lang))
        return
    if not message.photo:
        await message.answer("Отправьте фото." if lang == "ru" else "Сурат фиристед.")
        return

    data = await state.get_data()
    photos = data.get("photos", [])
    photos.append(message.photo[-1].file_id)
    await state.update_data(photos=photos)

    text = "Фото добавлено. Отправьте еще или введите описание аккаунта." if lang == "ru" else "Сурат илова шуд. Боз фиристед ё тавсифи ҳисобро ворид кунед."
    await message.answer(text)
    await state.set_state(SellAccount.entering_info)

@dp.message(SellAccount.entering_info)
async def process_sell_info(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    if message.text in ["← Назад", "← Бозгашт"]:
        await state.clear()
        await message.answer("Главное меню / Менюи асосӣ", reply_markup=get_main_menu(lang))
        return
    info = message.text.strip()
    await state.update_data(info=info)

    text = "Введите цену аккаунта (например, 100см)." if lang == "ru" else "Нархи ҳисобро ворид кунед (масалан, 100см)."
    await message.answer(text)
    await state.set_state(SellAccount.entering_price)

@dp.message(SellAccount.entering_price)
async def process_sell_price(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    if message.text in ["← Назад", "← Бозгашт"]:
        await state.clear()
        await message.answer("Главное меню / Менюи асосӣ", reply_markup=get_main_menu(lang))
        return
    price = message.text.strip()
    await state.update_data(price=price)

    text = "Введите ваш номер телефона для связи." if lang == "ru" else "Рақами телефони худро барои тамос ворид кунед."
    await message.answer(text)
    await state.set_state(SellAccount.entering_phone)

@dp.message(SellAccount.entering_phone)
async def process_sell_phone(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    if message.text in ["← Назад", "← Бозгашт"]:
        await state.clear()
        await message.answer("Главное меню / Менюи асосӣ", reply_markup=get_main_menu(lang))
        return
    phone = message.text.strip()
    data = await state.get_data()

    # Сохранение аккаунта
    account = {
        "seller_id": user_id,
        "photos": data["photos"],
        "info": data["info"],
        "price": data["price"],
        "phone": phone
    }
    accounts_for_sale.append(account)

    text = "Аккаунт выставлен на продажу! ✅" if lang == "ru" else "Ҳисоб ба фурӯш гузошта шуд! ✅"
    await message.answer(text, reply_markup=get_main_menu(lang))
    await state.clear()

@dp.message(F.text.in_(["Купить аккаунт", "Хариди ҳисоб"]))
async def buy_account_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    text = "Введите желаемую цену (например, 100см)." if lang == "ru" else "Нархи дилхоҳро ворид кунед (масалан, 100см)."
    await message.answer(text, reply_markup=get_back_keyboard(lang))
    await state.set_state(BuyAccount.entering_price)

@dp.message(BuyAccount.entering_price)
async def process_buy_price(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    if message.text in ["← Назад", "← Бозгашт"]:
        await state.clear()
        await message.answer("Главное меню / Менюи асосӣ", reply_markup=get_main_menu(lang))
        return
    desired_price = message.text.strip()

    matching_accounts = [acc for acc in accounts_for_sale if acc["price"] == desired_price]

    if not matching_accounts:
        available_prices = set(acc["price"] for acc in accounts_for_sale)
        text_ru = f"Нет аккаунтов за {desired_price}. Доступные цены: {', '.join(available_prices)}"
        text_tj = f"Ҳисобҳо барои {desired_price} нест. Нархҳои дастрас: {', '.join(available_prices)}"
        await message.answer(text_ru if lang == "ru" else text_tj, reply_markup=get_main_menu(lang))
        await state.clear()
        return

    for acc in matching_accounts:
        for photo_id in acc["photos"]:
            await bot.send_photo(message.chat.id, photo_id)
        text_ru = f"Инфо: {acc['info']}\nЦена: {acc['price']}\nТелефон: {acc['phone']} (нажмите для чата)"
        text_tj = f"Маълумот: {acc['info']}\nНарх: {acc['price']}\nТелефон: {acc['phone']} (пахш кунед барои чат)"
        await message.answer(text_ru if lang == "ru" else text_tj)

    await state.clear()

@dp.message(F.text.in_(["Мой профиль", "Профили ман"]))
async def profile_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    ud = user_data[user_id]
    text_ru = f"Имя: {ud['name']}\nТелефон: {ud['phone']}\nID игры: {ud['game_id']}"
    text_tj = f"Ном: {ud['name']}\nТелефон: {ud['phone']}\nID-и бозӣ: {ud['game_id']}"
    await message.answer(text_ru if lang == "ru" else text_tj, reply_markup=get_profile_keyboard(lang))

@dp.message(F.text.in_(["Редактировать ✏️", "Таҳрир кардан ✏️"]))
async def edit_profile_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    text = "Введите новое имя:" if lang == "ru" else "Номи навро ворид кунед:"
    await message.answer(text, reply_markup=get_back_keyboard(lang))
    await state.set_state(ProfileEdit.editing_name)

@dp.message(ProfileEdit.editing_name)
async def process_edit_name(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    if message.text in ["← Назад", "← Бозгашт"]:
        await state.clear()
        await message.answer("Главное меню / Менюи асосӣ", reply_markup=get_main_menu(lang))
        return
    user_data[user_id]["name"] = message.text.strip()
    text = "Введите новый телефон:" if lang == "ru" else "Телефони навро ворид кунед:"
    await message.answer(text)
    await state.set_state(ProfileEdit.editing_phone)

@dp.message(ProfileEdit.editing_phone)
async def process_edit_phone(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    if message.text in ["← Назад", "← Бозгашт"]:
        await state.clear()
        await message.answer("Главное меню / Менюи асосӣ", reply_markup=get_main_menu(lang))
        return
    user_data[user_id]["phone"] = message.text.strip()
    text = "Введите новый ID игры:" if lang == "ru" else "ID-и нави бозиро ворид кунед:"
    await message.answer(text)
    await state.set_state(ProfileEdit.editing_game_id)

@dp.message(ProfileEdit.editing_game_id)
async def process_edit_game_id(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    if message.text in ["← Назад", "← Бозгашт"]:
        await state.clear()
        await message.answer("Главное меню / Менюи асосӣ", reply_markup=get_main_menu(lang))
        return
    user_data[user_id]["game_id"] = message.text.strip()
    text = "Профиль обновлен! ✅" if lang == "ru" else "Профил навсозӣ шуд! ✅"
    await message.answer(text, reply_markup=get_main_menu(lang))
    await state.clear()

@dp.message(F.text.in_(["← Назад", "← Бозгашт"]))
async def back_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    lang = user_data.get(user_id, {"lang": "ru"})["lang"]
    await state.clear()
    await message.answer("Главное меню / Менюи асосӣ", reply_markup=get_main_menu(lang))

# ------------------ ЗАПУСК БОТА ------------------
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())