from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler
from cryptography.fernet import Fernet, InvalidToken
import random
import string
import os

# Состояния
ENCRYPT_TEXT, DECRYPT_TEXT, GENPASS_LENGTH, CHECKPASS_TEXT = range(4)

# Ключ
def load_or_create_key():
    if os.path.exists("key.key"):
        with open("key.key", "rb") as f:
            return f.read()
    key = Fernet.generate_key()
    with open("key.key", "wb") as f:
        f.write(key)
    return key

KEY = load_or_create_key()
fernet = Fernet(KEY)

# Пароли
def check_password_strength(password: str):
    length = len(password) >= 8
    digit = any(c.isdigit() for c in password)
    upper = any(c.isupper() for c in password)
    lower = any(c.islower() for c in password)
    special = any(c in string.punctuation for c in password)
    score = sum([length, digit, upper, lower, special])
    return score, length, digit, upper, lower, special

def generate_password(length=12):
    chars = string.ascii_letters + string.digits + string.punctuation
    return ''.join(random.choice(chars) for _ in range(length))

# Шифрование текста
def encrypt_text(msg: str):
    return fernet.encrypt(msg.encode()).decode()

def decrypt_text(msg: str):
    try:
        return fernet.decrypt(msg.encode()).decode()
    except InvalidToken:
        return "Ошибка! Невозможно расшифровать сообщение."

# Шифрование файлов
def encrypt_file(file_path):
    with open(file_path, "rb") as f:
        data = f.read()
    encrypted_data = fernet.encrypt(data)
    out_file = file_path + ".enc"
    with open(out_file, "wb") as f:
        f.write(encrypted_data)
    return out_file

def decrypt_file(file_path):
    with open(file_path, "rb") as f:
        data = f.read()
    decrypted_data = fernet.decrypt(data)
    new_name = file_path.replace(".enc", "")
    with open(new_name, "wb") as f:
        f.write(decrypted_data)
    return new_name

# ОБРАБОТЧИКИ
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я бот для защиты информации.\n"
        "Команды:\n"
        "/encrypt — зашифровать текст\n"
        "/decrypt — расшифровать текст\n"
        "/genpass — сгенерировать пароль\n"
        "/checkpass — проверить надёжность пароля\n"
        "Можно отправлять файлы: я их зашифрую или расшифрую (.enc)."
    )

# Текст
async def encrypt_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["Отмена"]]
    await update.message.reply_text(
        "Отправьте текст для шифрования:",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)
    )
    return ENCRYPT_TEXT

async def decrypt_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["Отмена"]]
    await update.message.reply_text(
        "Отправьте текст для расшифровки:",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)
    )
    return DECRYPT_TEXT

async def encrypt_receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text.lower() == "отмена":
        await update.message.reply_text("Операция отменена.", reply_markup=ReplyKeyboardRemove())
        return ConversationHandler.END
    encrypted = encrypt_text(text)
    await update.message.reply_text(f"Зашифровано:\n```\n{encrypted}\n```",
                                    parse_mode="Markdown",
                                    reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

async def decrypt_receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text.lower() == "отмена":
        await update.message.reply_text("Операция отменена.", reply_markup=ReplyKeyboardRemove())
        return ConversationHandler.END
    decrypted = decrypt_text(text)
    await update.message.reply_text(f"Расшифровано:\n```\n{decrypted}\n```",
                                    parse_mode="Markdown",
                                    reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

# Генерация пароля
async def genpass_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["Отмена"]]
    await update.message.reply_text(
        "Введите длину пароля (по умолчанию 12):",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)
    )
    return GENPASS_LENGTH

async def genpass_receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text.lower() == "отмена":
        await update.message.reply_text("Операция отменена.", reply_markup=ReplyKeyboardRemove())
        return ConversationHandler.END
    length = int(text) if text.isdigit() else 12
    password = generate_password(length)
    await update.message.reply_text(f"Сгенерированный пароль:\n```\n{password}\n```",
                                    parse_mode="Markdown",
                                    reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

# Проверка пароля
async def checkpass_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["Отмена"]]
    await update.message.reply_text(
        "Введите пароль для проверки:",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)
    )
    return CHECKPASS_TEXT

async def checkpass_receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text.lower() == "отмена":
        await update.message.reply_text("Операция отменена.", reply_markup=ReplyKeyboardRemove())
        return ConversationHandler.END
    score, length, digit, upper, lower, special = check_password_strength(text)
    strength = ["Очень слабый", "Слабый", "Средний", "Хороший", "Сильный"][score-1]
    await update.message.reply_text(
        f"Надёжность пароля: {strength}\n"
        f"Длина >=8: {length}\n"
        f"Есть цифра: {digit}\n"
        f"Есть заглавная буква: {upper}\n"
        f"Есть строчная буква: {lower}\n"
        f"Есть спецсимвол: {special}",
        reply_markup=ReplyKeyboardRemove()
    )
    return ConversationHandler.END

# Файлы
async def file_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.document:
        await update.message.reply_text("Пожалуйста, отправьте файл.")
        return

    file = await update.message.document.get_file()
    file_path = update.message.document.file_name
    await file.download_to_drive(file_path)

    out_file = None
    try:
        if file_path.endswith(".enc"):
            # Расшифровка
            out_file = decrypt_file(file_path)
        else:
            # Шифрование
            out_file = encrypt_file(file_path)

        # Отправляем результат
        with open(out_file, "rb") as f:
            await update.message.reply_document(document=f, filename=os.path.basename(out_file))

    except Exception as e:
        await update.message.reply_text(f"Ошибка при обработке файла: {e}")
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)
        if out_file and os.path.exists(out_file):
            os.remove(out_file)

# запуск 
def main():
    app = ApplicationBuilder().token("8566547434:AAEqeLCsQNzyuFu3Nlg2nBMDB6B0TOk3i_Q").build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Document.ALL & ~filters.COMMAND, file_handler))

    encrypt_conv = ConversationHandler(
        entry_points=[CommandHandler("encrypt", encrypt_start)],
        states={ENCRYPT_TEXT: [MessageHandler(filters.TEXT & ~filters.COMMAND, encrypt_receive)]},
        fallbacks=[CommandHandler("cancel", lambda u, c: ConversationHandler.END)]
    )
    decrypt_conv = ConversationHandler(
        entry_points=[CommandHandler("decrypt", decrypt_start)],
        states={DECRYPT_TEXT: [MessageHandler(filters.TEXT & ~filters.COMMAND, decrypt_receive)]},
        fallbacks=[CommandHandler("cancel", lambda u, c: ConversationHandler.END)]
    )
    genpass_conv = ConversationHandler(
        entry_points=[CommandHandler("genpass", genpass_start)],
        states={GENPASS_LENGTH: [MessageHandler(filters.TEXT & ~filters.COMMAND, genpass_receive)]},
        fallbacks=[CommandHandler("cancel", lambda u, c: ConversationHandler.END)]
    )
    checkpass_conv = ConversationHandler(
        entry_points=[CommandHandler("checkpass", checkpass_start)],
        states={CHECKPASS_TEXT: [MessageHandler(filters.TEXT & ~filters.COMMAND, checkpass_receive)]},
        fallbacks=[CommandHandler("cancel", lambda u, c: ConversationHandler.END)]
    )

    app.add_handler(encrypt_conv)
    app.add_handler(decrypt_conv)
    app.add_handler(genpass_conv)
    app.add_handler(checkpass_conv)

    print("Бот запущен...")
    app.run_polling()

if __name__ == "__main__":
    main()
