import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from handlers.start_ai import router as start_router
from handlers.main_ai import router as ask_router
from handlers.num_ai import router as num_router
from handlers.color_ai import router as color_router

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Токен бота
API_TOKEN = '8835728674:AAHdG9FdEBi0fzwa48T-ItJI2Fas0YAJwPs'

# Инициализация бота и диспетчера
bot = Bot(token=API_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Регистрация роутеров
dp.include_router(start_router)
dp.include_router(ask_router)
dp.include_router(num_router)
dp.include_router(color_router)

async def main():
    print("Бот ArtikAI запущен!")
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())