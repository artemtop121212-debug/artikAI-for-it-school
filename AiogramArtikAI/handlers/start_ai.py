from aiogram import Router, types
from aiogram.filters import Command

router = Router()

@router.message(Command("start"))
async def cmd_start(message: types.Message):
    welcome_text = """
🎨 Привет! Я ArtikAI - нейро-бот!

Я умею:
📝 /ask {текст} - ответить на твои вопросы
🔢 /num - определить число на фото
🎨 /color - определить цвета на фото

Просто отправь мне команду и я помогу тебе!
"""
    await message.answer(welcome_text)

@router.message(Command("help"))
async def cmd_help(message: types.Message):
    help_text = """
🤖 Команды ArtikAI:

📝 /ask {твой вопрос} - задай мне любой вопрос
Пример: /ask Какая столица Франции?

🔢 /num - отправь фото с числом (с подписью /num)
Я определю, что за число на картинке

🎨 /color - отправь фото (с подписью /color)
Я расскажу, какие цвета есть на изображении

Всегда рад помочь! 😊
"""
    await message.answer(help_text)