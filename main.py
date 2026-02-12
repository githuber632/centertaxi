import asyncio
import logging
import sys
import time
import json
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton, 
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.exceptions import TelegramBadRequest

# ===========================
# КОНФИГУРАЦИЯ (CONFIG)
# ===========================

BOT_TOKEN = "8551427656:AAGOPsUqMHrtaqe3QutGPJaOoaCuTwVV0Xg"
OWNER_IDS = [7912639911, 7517039097]  # ID Владельцев (список)
SUPPORT_PHONE = "+998992001111"
DB_FILE = "bot_database.json"

# ===========================
# БАЗА ДАННЫХ (JSON)
# ===========================

def init_db():
    if not os.path.exists(DB_FILE):
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump({"users": {}, "admins": []}, f, indent=4)

def read_db():
    with open(DB_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def write_db(data):
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def add_user(user_id, username, full_name):
    db = read_db()
    user_id_str = str(user_id)
    if user_id_str not in db["users"]:
        db["users"][user_id_str] = {
            "username": username,
            "full_name": full_name,
            "lang": None, 
            "phone": None, # Добавлено поле телефона
            "joined_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        write_db(db)
    else:
        # Обновляем данные
        db["users"][user_id_str]["username"] = username
        db["users"][user_id_str]["full_name"] = full_name
        write_db(db)

def update_user_lang(user_id, lang):
    db = read_db()
    user_id_str = str(user_id)
    if user_id_str not in db["users"]:
        add_user(user_id, "Unknown", "Unknown")
        db = read_db()
    
    db["users"][user_id_str]["lang"] = lang
    write_db(db)

def update_user_phone(user_id, phone):
    db = read_db()
    user_id_str = str(user_id)
    if user_id_str in db["users"]:
        db["users"][user_id_str]["phone"] = phone
        write_db(db)

def get_user_lang(user_id):
    db = read_db()
    return db.get("users", {}).get(str(user_id), {}).get("lang", None)

def get_user_phone(user_id):
    db = read_db()
    return db.get("users", {}).get(str(user_id), {}).get("phone", None)

def add_admin(user_id):
    db = read_db()
    if user_id not in db["admins"]:
        db["admins"].append(user_id)
        write_db(db)
        return True
    return False

def remove_admin(user_id):
    db = read_db()
    if user_id in db["admins"]:
        db["admins"].remove(user_id)
        write_db(db)
        return True
    return False

def get_all_admins():
    db = read_db()
    admins = db.get("admins", [])
    for owner_id in OWNER_IDS:
        if owner_id not in admins:
            admins.append(owner_id)
    return admins

def is_admin(user_id):
    return user_id in get_all_admins()

def get_users_as_text():
    db = read_db()
    users = db.get("users", {})
    if not users:
        return "База данных пользователей пуста."
    
    text = "👥 **База данных пользователей:**\n\n"
    for user_id, data in users.items():
        text += (
            f"**ID:** `{user_id}`\n"
            f"**Username:** @{data.get('username', 'N/A')}\n"
            f"**Full Name:** {data.get('full_name', 'N/A')}\n"
            f"**Phone:** {data.get('phone', 'N/A')}\n"
            f"**Lang:** {data.get('lang', 'N/A')}\n"
            f"**Joined:** {data.get('joined_at', 'N/A')}\n"
            f"--------------------\n"
        )
    return text

# ===========================
# ТЕКСТЫ (TEXTS)
# ===========================

TEXTS = {
    "ru": {
        "welcome": "Добро пожаловать в Center Taxi! Пожалуйста, выберите язык.",
        "ask_phone": "Пожалуйста, отправьте свой номер телефона для регистрации, нажав на кнопку ниже.",
        "phone_button": "📱 Отправить номер телефона",
        "menu": "Главное меню:",
        "contact_support": "📞 Связаться с поддержкой",
        "complaint": "📝 Оставить жалобу",
        "question": "❓ Задать вопрос",
        "info": "ℹ️ Информация",
        "change_language": "🌐 Сменить язык",
        "info_text": f"Center Taxi - ваш надежный партнер.\nМы работаем 24/7.\nКонтакты: {SUPPORT_PHONE}",
        "support_phone_text": f"📞 Номер поддержки: {SUPPORT_PHONE}\nВы можете позвонить или написать нам здесь.",
        "choose_complaint": "Выберите причину жалобы:",
        "ask_driver_number": "Пожалуйста, введите номер таксиста (например, номер машины или телефона).",
        "driver_late": "🚕 Водитель опоздал",
        "rude_behavior": "❌ Грубое поведение",
        "wrong_price": "💰 Неправильная цена",
        "wrong_route": "📍 Ошибка маршрута",
        "other_reason": "✍️ Другая причина",
        "write_complaint": "Теперь, пожалуйста, опишите вашу жалобу:",
        "write_question": "Пожалуйста, напишите ваш вопрос:",
        "write_support": "Напишите сообщение для поддержки:",
        "message_sent": "Ваше сообщение отправлено администраторам. Ожидайте ответа.",
        "admin_reply": "💬 Ответ от администратора:\n\n",
        "language_selected": "Язык выбран: Русский 🇷🇺",
        "back": "🔙 Назад",
        "owner_welcome": "👋 Привет, Владелец! Выберите действие:",
        "admin_welcome": "👋 Привет, Админ! Вы будете получать сообщения от пользователей.",
        "database": "📊 База данных",
        "add_admin": "➕ Добавить админа",
        "del_admin": "➖ Удалить админа",
        "admin_added": "✅ Пользователь назначен админом.",
        "admin_deleted": "❌ Пользователь удален из админов.",
        "user_already_admin": "⚠️ Этот пользователь уже админ.",
        "admin_not_found": "⚠️ Такого админа нет в списке.",
        "enter_id": "Введите ID пользователя (число):",
        "id_must_be_number": "ID должен быть числом.",
        "reply_prompt": "✍️ Введите ответ для пользователя {user_id}:",
        "reply_sent": "✅ Ответ отправлен.",
        "reply_error": "❌ Ошибка при отправке: {e}",
        "menu_label": "Меню:",
        "no_rights": "У вас нет прав."
    },
    "uz": {
        "welcome": "Center Taxi-ga xush kelibsiz! Iltimos, tilni tanlang.",
        "ask_phone": "Ro'yxatdan o'tish uchun pastdagi tugmani bosib telefon raqamingizni yuboring.",
        "phone_button": "📱 Telefon raqamni yuborish",
        "menu": "Asosiy menyu:",
        "contact_support": "📞 Qo'llab-quvvatlash xizmati",
        "complaint": "📝 Shikoyat qoldirish",
        "question": "❓ Savol berish",
        "info": "ℹ️ Ma'lumot",
        "change_language": "🌐 Tilni o'zgartirish",
        "info_text": f"Center Taxi - sizning ishonchli hamkoringiz.\nBiz 24/7 ishlaymiz.\nKontaktlar: {SUPPORT_PHONE}",
        "support_phone_text": f"📞 Qo'llab-quvvatlash raqami: {SUPPORT_PHONE}\nSiz qo'ng'iroq qilishingiz yoki shu yerda yozishingiz mumkin.",
        "choose_complaint": "Shikoyat sababini tanlang:",
        "ask_driver_number": "Iltimos, taksi haydovchisining raqamini kiriting (masalan, mashina yoki telefon raqami).",
        "driver_late": "🚕 Haydovchi kechikdi",
        "rude_behavior": "❌ Qo'pol muomala",
        "wrong_price": "💰 Noto'g'ri narx",
        "wrong_route": "📍 Marshrut xatosi",
        "other_reason": "✍️ Boshqa sabab",
        "write_complaint": "Endi, iltimos, shikoyatingizni yozib qoldiring:",
        "write_question": "Iltimos, savolingizni yozing:",
        "write_support": "Qo'llab-quvvatlash xizmatiga xabar yozing:",
        "message_sent": "Xabaringiz administratorlarga yuborildi. Javob kuting.",
        "admin_reply": "💬 Administratordan javob:\n\n",
        "language_selected": "Til tanlandi: O'zbek 🇺🇿",
        "back": "🔙 Orqaga",
        "owner_welcome": "👋 Salom, Egasi! Harakatni tanlang:",
        "admin_welcome": "👋 Salom, Admin! Siz foydalanuvchilardan xabarlar olasiz.",
        "database": "📊 Ma'lumotlar bazasi",
        "add_admin": "➕ Admin qo'shish",
        "del_admin": "➖ Admin o'chirish",
        "admin_added": "✅ Foydalanuvchi admin etib tayinlandi.",
        "admin_deleted": "❌ Foydalanuvchi adminlardan olib tashlandi.",
        "user_already_admin": "⚠️ Bu foydalanuvchi allaqachon admin.",
        "admin_not_found": "⚠️ Bunday admin ro'yxatda yo'q.",
        "enter_id": "Foydalanuvchi ID sini kiriting (raqam):",
        "id_must_be_number": "ID raqam bo'lishi kerak.",
        "reply_prompt": "✍️ Foydalanuvchi {user_id} uchun javob kiriting:",
        "reply_sent": "✅ Javob yuborildi.",
        "reply_error": "❌ Yuborishda xatolik: {e}",
        "menu_label": "Menyu:",
        "no_rights": "Sizda huquq yo'q."
    }
}

# ===========================
# КЛАВИАТУРЫ (KEYBOARDS)
# ===========================

def get_language_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Русский 🇷🇺", callback_data="lang_ru")],
        [InlineKeyboardButton(text="O'zbek 🇺🇿", callback_data="lang_uz")]
    ])

def get_phone_keyboard(lang):
    t = TEXTS[lang]
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=t["phone_button"], request_contact=True)]
    ], resize_keyboard=True)

def get_main_keyboard(lang):
    t = TEXTS[lang]
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=t["contact_support"]), KeyboardButton(text=t["complaint"])],
        [KeyboardButton(text=t["question"]), KeyboardButton(text=t["info"])],
        [KeyboardButton(text=t["change_language"])]
    ], resize_keyboard=True)

def get_complaint_keyboard(lang):
    t = TEXTS[lang]
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=t["driver_late"]), KeyboardButton(text=t["rude_behavior"])],
        [KeyboardButton(text=t["wrong_price"]), KeyboardButton(text=t["wrong_route"])],
        [KeyboardButton(text=t["other_reason"])],
        [KeyboardButton(text=t["back"])]
    ], resize_keyboard=True)

def get_back_keyboard(lang):
    t = TEXTS[lang]
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=t["back"])]], resize_keyboard=True)

def get_owner_keyboard(lang):
    t = TEXTS[lang]
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=t["database"])],
        [KeyboardButton(text=t["add_admin"]), KeyboardButton(text=t["del_admin"])],
        [KeyboardButton(text=t["change_language"])]
    ], resize_keyboard=True)

def get_admin_keyboard(lang):
    t = TEXTS[lang]
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text=t["change_language"])]
    ], resize_keyboard=True)

def get_admin_reply_keyboard(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="↩️ Ответить", callback_data=f"reply_{user_id}")]
    ])

# ===========================
# ЛОГИКА БОТА (MAIN LOGIC)
# ===========================

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(name)s - %(message)s", handlers=[logging.FileHandler("bot_logs.log", encoding='utf-8'), logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

class Form(StatesGroup):
    waiting_for_phone = State() # Новое состояние для телефона
    waiting_for_complaint_reason = State()
    waiting_for_driver_number = State()
    waiting_for_complaint_text = State()
    waiting_for_question = State()
    waiting_for_support_message = State()
    waiting_for_new_admin_id = State()
    waiting_for_del_admin_id = State()
    admin_replying = State()

# --- Хендлеры ---

@dp.message(CommandStart())
async def command_start_handler(message: Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    add_user(user_id, message.from_user.username, message.from_user.full_name)
    
    # Проверяем, выбран ли язык
    lang = get_user_lang(user_id)
    phone = get_user_phone(user_id)
    
    if not lang:
        # 1. Если язык не выбран, предлагаем выбрать
        await message.answer(TEXTS["ru"]["welcome"], reply_markup=get_language_keyboard())
    elif not phone and user_id not in OWNER_IDS and not is_admin(user_id):
        # 2. Если язык есть, но нет телефона (и это не админ), просим телефон
        await state.set_state(Form.waiting_for_phone)
        await message.answer(TEXTS[lang]["ask_phone"], reply_markup=get_phone_keyboard(lang))
    else:
        # 3. Если все есть, пускаем в меню
        if user_id in OWNER_IDS:
            await message.answer(TEXTS[lang]["owner_welcome"], reply_markup=get_owner_keyboard(lang))
        elif is_admin(user_id):
            await message.answer(TEXTS[lang]["admin_welcome"], reply_markup=get_admin_keyboard(lang))
        else:
            await message.answer(TEXTS[lang]["menu"], reply_markup=get_main_keyboard(lang))

@dp.callback_query(F.data.startswith("lang_"))
async def language_handler(callback: CallbackQuery, state: FSMContext):
    lang = callback.data.split("_")[1]
    user_id = callback.from_user.id
    update_user_lang(user_id, lang)
    
    t = TEXTS[lang]
    await callback.message.delete()
    
    # После выбора языка проверяем телефон
    phone = get_user_phone(user_id)
    
    if user_id in OWNER_IDS:
        await callback.message.answer(t["language_selected"], reply_markup=get_owner_keyboard(lang))
        await callback.message.answer(t["owner_welcome"])
    elif is_admin(user_id):
        await callback.message.answer(t["language_selected"], reply_markup=get_admin_keyboard(lang))
        await callback.message.answer(t["admin_welcome"])
    elif not phone:
        # Если обычный юзер и нет телефона -> просим телефон
        await state.set_state(Form.waiting_for_phone)
        await callback.message.answer(t["language_selected"])
        await callback.message.answer(t["ask_phone"], reply_markup=get_phone_keyboard(lang))
    else:
        # Если телефон уже есть -> меню
        await callback.message.answer(t["language_selected"], reply_markup=get_main_keyboard(lang))
    
    await callback.answer()

# --- Обработка получения телефона ---
@dp.message(Form.waiting_for_phone, F.contact)
@dp.message(Form.waiting_for_phone, F.text) # На случай если введут текстом, хотя лучше кнопкой
async def phone_handler(message: Message, state: FSMContext):
    user_id = message.from_user.id
    lang = get_user_lang(user_id) or "ru"
    
    phone = None
    if message.contact:
        phone = message.contact.phone_number
    else:
        # Если прислали текст, можно попробовать сохранить его, или попросить кнопку
        phone = message.text
    
    update_user_phone(user_id, phone)
    await state.clear()
    
    await message.answer(TEXTS[lang]["menu"], reply_markup=get_main_keyboard(lang))

# --- Общая логика смены языка (для всех) ---
@dp.message(lambda message: message.text in [TEXTS["ru"]["change_language"], TEXTS["uz"]["change_language"]])
async def change_language_handler(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(TEXTS["ru"]["welcome"], reply_markup=get_language_keyboard())

# --- Админские команды (Владелец) ---

@dp.message(lambda message: message.text in [TEXTS["ru"]["database"], TEXTS["uz"]["database"]])
@dp.message(Command("database"))
async def database_handler(message: Message):
    if message.from_user.id not in OWNER_IDS:
        return
    
    db = read_db()
    users = db.get("users", {})
    
    if not users:
        await message.answer("База данных пользователей пуста.")
        return

    current_message = "👥 <b>База данных пользователей:</b>\n\n"
    
    for user_id, data in users.items():
        username = str(data.get('username', 'N/A')).replace("<", "&lt;").replace(">", "&gt;").replace("&", "&amp;")
        full_name = str(data.get('full_name', 'N/A')).replace("<", "&lt;").replace(">", "&gt;").replace("&", "&amp;")
        phone = str(data.get('phone', 'N/A'))
        
        entry = (
            f"<b>ID:</b> <code>{user_id}</code>\n"
            f"<b>Username:</b> @{username}\n"
            f"<b>Full Name:</b> {full_name}\n"
            f"<b>Phone:</b> {phone}\n"
            f"<b>Lang:</b> {data.get('lang', 'N/A')}\n"
            f"<b>Joined:</b> {data.get('joined_at', 'N/A')}\n"
            f"--------------------\n"
        )
        
        if len(current_message) + len(entry) > 4000:
            await message.answer(current_message, parse_mode="HTML")
            current_message = entry
        else:
            current_message += entry
            
    if current_message:
        await message.answer(current_message, parse_mode="HTML")

@dp.message(lambda message: message.text in [TEXTS["ru"]["add_admin"], TEXTS["uz"]["add_admin"]])
async def add_admin_start(message: Message, state: FSMContext):
    if message.from_user.id not in OWNER_IDS: return
    lang = get_user_lang(message.from_user.id) or "ru"
    await state.set_state(Form.waiting_for_new_admin_id)
    await message.answer(TEXTS[lang]["enter_id"], reply_markup=None)

@dp.message(Form.waiting_for_new_admin_id)
async def add_admin_finish(message: Message, state: FSMContext):
    lang = get_user_lang(message.from_user.id) or "ru"
    if not message.text.isdigit():
        await message.answer(TEXTS[lang]["id_must_be_number"])
        return
    
    if add_admin(int(message.text)):
        await message.answer(TEXTS[lang]["admin_added"], reply_markup=get_owner_keyboard(lang))
    else:
        await message.answer(TEXTS[lang]["user_already_admin"], reply_markup=get_owner_keyboard(lang))
    await state.clear()

@dp.message(lambda message: message.text in [TEXTS["ru"]["del_admin"], TEXTS["uz"]["del_admin"]])
async def del_admin_start(message: Message, state: FSMContext):
    if message.from_user.id not in OWNER_IDS: return
    lang = get_user_lang(message.from_user.id) or "ru"
    await state.set_state(Form.waiting_for_del_admin_id)
    await message.answer(TEXTS[lang]["enter_id"], reply_markup=None)

@dp.message(Form.waiting_for_del_admin_id)
async def del_admin_finish(message: Message, state: FSMContext):
    lang = get_user_lang(message.from_user.id) or "ru"
    if not message.text.isdigit():
        await message.answer(TEXTS[lang]["id_must_be_number"])
        return
    
    if remove_admin(int(message.text)):
        await message.answer(TEXTS[lang]["admin_deleted"], reply_markup=get_owner_keyboard(lang))
    else:
        await message.answer(TEXTS[lang]["admin_not_found"], reply_markup=get_owner_keyboard(lang))
    await state.clear()

# --- Логика ответов админа ---

@dp.callback_query(F.data.startswith("reply_"))
async def admin_reply_callback(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    lang = get_user_lang(user_id) or "ru"
    
    if not is_admin(user_id):
        await callback.answer(TEXTS[lang]["no_rights"], show_alert=True)
        return
    
    target_user_id = int(callback.data.split("_")[1])
    await state.set_state(Form.admin_replying)
    await state.update_data(reply_to_user_id=target_user_id)
    
    await callback.message.answer(TEXTS[lang]["reply_prompt"].format(user_id=target_user_id))
    await callback.answer()

@dp.message(Form.admin_replying)
async def admin_reply_text(message: Message, state: FSMContext):
    data = await state.get_data()
    target_user_id = data.get("reply_to_user_id")
    user_id = message.from_user.id
    lang = get_user_lang(user_id) or "ru"
    
    if target_user_id:
        user_lang = get_user_lang(target_user_id) or "ru"
        reply_prefix = TEXTS[user_lang]["admin_reply"]
        try:
            await bot.send_message(target_user_id, f"{reply_prefix}{message.text}")
            await message.answer(TEXTS[lang]["reply_sent"])
        except Exception as e:
            await message.answer(TEXTS[lang]["reply_error"].format(e=e))
    
    await state.clear()
    
    # Возврат в меню
    if user_id in OWNER_IDS:
        await message.answer(TEXTS[lang]["menu_label"], reply_markup=get_owner_keyboard(lang))
    elif is_admin(user_id):
        await message.answer(TEXTS[lang]["menu_label"], reply_markup=get_admin_keyboard(lang))

# --- Пользовательская логика ---

@dp.message(F.text)
async def user_logic_handler(message: Message, state: FSMContext):
    user_id = message.from_user.id
    # Админы и владелец не должны попадать сюда, если текст совпадает с их командами
    if is_admin(user_id): return 

    lang = get_user_lang(user_id) or "ru"
    t = TEXTS[lang]
    text = message.text
    current_state = await state.get_state()

    # Если мы ждем телефон, но пришел текст (и это не контакт), обрабатываем это в phone_handler
    if current_state == Form.waiting_for_phone:
        await phone_handler(message, state)
        return

    # Обработка кнопок меню
    if text == t["contact_support"]:
        await message.answer(t["support_phone_text"])
        await state.set_state(Form.waiting_for_support_message)
        await message.answer(t["write_support"], reply_markup=get_back_keyboard(lang))
    elif text == t["complaint"]:
        await state.set_state(Form.waiting_for_complaint_reason)
        await message.answer(t["choose_complaint"], reply_markup=get_complaint_keyboard(lang))
    elif text == t["question"]:
        await state.set_state(Form.waiting_for_question)
        await message.answer(t["write_question"], reply_markup=get_back_keyboard(lang))
    elif text == t["info"]:
        await message.answer(t["info_text"])
    elif text == t["back"]:
        await state.clear()
        await message.answer(t["menu"], reply_markup=get_main_keyboard(lang))
    
    # Обработка состояний FSM
    elif current_state == Form.waiting_for_complaint_reason:
        await state.update_data(reason=text)
        await state.set_state(Form.waiting_for_driver_number)
        await message.answer(t["ask_driver_number"], reply_markup=get_back_keyboard(lang))
    elif current_state == Form.waiting_for_driver_number:
        await state.update_data(driver_number=text)
        await state.set_state(Form.waiting_for_complaint_text)
        await message.answer(t["write_complaint"], reply_markup=get_back_keyboard(lang))
    elif current_state == Form.waiting_for_complaint_text:
        data = await state.get_data()
        context = f"ЖАЛОБА ({data.get('reason', '')})\n🚕 Водитель: {data.get('driver_number', '')}"
        await send_to_admins(message, context)
        await message.answer(t["message_sent"], reply_markup=get_main_keyboard(lang))
        await state.clear()
    elif current_state in [Form.waiting_for_question, Form.waiting_for_support_message]:
        context = "ВОПРОС" if current_state == Form.waiting_for_question else "ПОДДЕРЖКА"
        await send_to_admins(message, context)
        await message.answer(t["message_sent"], reply_markup=get_main_keyboard(lang))
        await state.clear()

async def send_to_admins(user_message: Message, context_text: str):
    user_id = user_message.from_user.id
    user_link = f"@{user_message.from_user.username}" if user_message.from_user.username else f"ID: {user_id}"
    phone = get_user_phone(user_id) or "Не указан"
    
    admin_text = (
        f"📩 <b>Новое обращение!</b>\n"
        f"👤 От: {user_link} (<code>{user_id}</code>)\n"
        f"📱 Тел: {phone}\n"
        f"📌 Контекст: {context_text}\n\n"
        f"📝 Текст:\n{user_message.text}"
    )
    
    for admin_id in get_all_admins():
        try:
            await bot.send_message(admin_id, admin_text, parse_mode="HTML", reply_markup=get_admin_reply_keyboard(user_id))
        except Exception as e:
            logger.error(f"Не удалось отправить сообщение админу {admin_id}: {e}")

async def main():
    init_db()
    logger.info("Бот запускается...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        if sys.platform == "win32":
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен")
