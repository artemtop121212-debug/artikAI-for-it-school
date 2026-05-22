import cv2
import numpy as np
from aiogram import Router, types
from aiogram.filters import Command
from PIL import Image
from collections import Counter
import io

router = Router()

# Словарь основных цветов
COLOR_NAMES = {
    'red': 'Красный',
    'orange': 'Оранжевый',
    'yellow': 'Желтый',
    'green': 'Зеленый',
    'blue': 'Синий',
    'purple': 'Фиолетовый',
    'pink': 'Розовый',
    'brown': 'Коричневый',
    'black': 'Черный',
    'white': 'Белый',
    'gray': 'Серый',
    'cyan': 'Голубой',
    'magenta': 'Пурпурный',
    'lime': 'Лаймовый',
    'navy': 'Темно-синий',
    'teal': 'Бирюзовый',
    'maroon': 'Бордовый',
    'olive': 'Оливковый'
}


@router.message(Command("color"))
async def cmd_color(message: types.Message):
    # Проверяем, есть ли фото в сообщении
    if not message.photo:
        await message.answer("❌ Пожалуйста, отправьте фото с подписью /color\nЯ определю цвета на изображении!")
        return

    # Получаем фото
    photo = message.photo[-1]  # Берем самое большое разрешение

    # Отправляем индикатор обработки
    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        # Скачиваем фото
        file = await message.bot.get_file(photo.file_id)
        file_path = file.file_path

        # Загружаем изображение в память
        image_data = await message.bot.download_file(file_path)

        # Конвертируем в формат для обработки
        image = Image.open(io.BytesIO(image_data.read()))

        # Обрабатываем изображение
        result = await process_color_recognition(image)

        await message.answer(f"🎨 Результат анализа цветов:\n\n{result}")

    except Exception as e:
        await message.answer(f"❌ Произошла ошибка при обработке изображения: {str(e)}")


def rgb_to_color_name(r, g, b):
    """
    Конвертирует RGB в название цвета
    """
    # Нормализуем значения
    r, g, b = r / 255.0, g / 255.0, b / 255.0

    # Определяем доминирующий цвет
    max_val = max(r, g, b)
    min_val = min(r, g, b)
    diff = max_val - min_val

    if diff < 0.1:  # Серый/черный/белый
        if max_val < 0.2:
            return 'black'
        elif max_val > 0.8:
            return 'white'
        else:
            return 'gray'

    # Определяем оттенок
    if r == max_val:
        if g > b * 2:
            return 'yellow'
        elif b > g:
            if b > 0.5:
                return 'magenta'
            else:
                return 'pink'
        else:
            return 'red'
    elif g == max_val:
        if r > b * 1.5:
            return 'lime'
        elif b > r:
            if b > 0.5:
                return 'cyan'
            else:
                return 'teal'
        else:
            return 'green'
    else:  # b == max_val
        if r > g * 1.5:
            return 'purple'
        elif g > r:
            return 'navy'
        else:
            return 'blue'


async def process_color_recognition(image: Image.Image) -> str:
    """
    Функция для распознавания цветов на изображении
    """
    # Конвертируем PIL Image в формат OpenCV
    img_array = np.array(image)

    if len(img_array.shape) == 3:
        # Конвертируем BGR в RGB если нужно
        if img_array.shape[2] == 3:
            img_rgb = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR) if image.mode == 'RGB' else img_array
        else:
            img_rgb = img_array[:, :, :3]
    else:
        img_rgb = cv2.cvtColor(img_array, cv2.COLOR_GRAY2RGB)

    # Уменьшаем изображение для ускорения обработки
    height, width = img_rgb.shape[:2]
    scale = min(1.0, 200 / max(height, width))
    new_width, new_height = int(width * scale), int(height * scale)
    img_resized = cv2.resize(img_rgb, (new_width, new_height))

    # Анализируем цвета
    pixels = img_resized.reshape(-1, 3)

    # Считаем частоту цветов
    color_counter = Counter()

    for pixel in pixels:
        r, g, b = pixel[2], pixel[1], pixel[0]  # OpenCV использует BGR
        color_name = rgb_to_color_name(r, g, b)
        color_counter[color_name] += 1

    # Получаем топ-5 цветов
    total_pixels = sum(color_counter.values())
    top_colors = color_counter.most_common(10)

    result_text = f"📊 Размер изображения: {width}x{height} пикселей\n\n"
    result_text += "🌈 Доминирующие цвета:\n\n"

    for i, (color, count) in enumerate(top_colors[:10], 1):
        percentage = (count / total_pixels) * 100
        if percentage < 1:  # Пропускаем цвета с очень маленьким процентом
            continue
        color_name_ru = COLOR_NAMES.get(color, color.capitalize())
        bar_length = int(percentage / 2)  # Для визуализации
        bar = "█" * min(bar_length, 25)
        result_text += f"{i}. {color_name_ru}: {percentage:.1f}%\n   {bar}\n\n"

    # Дополнительная информация
    result_text += "📝 Дополнительная информация:\n"
    result_text += f"• Всего найдено уникальных цветов: {len(color_counter)}\n"

    # Определяем общую цветовую тему
    dominant_color = top_colors[0][0]
    if dominant_color in ['black', 'gray', 'white']:
        result_text += "• Общая тема: Монохромная\n"
    elif dominant_color in ['red', 'orange', 'yellow']:
        result_text += "• Общая тема: Теплая\n"
    elif dominant_color in ['blue', 'green', 'cyan', 'teal', 'navy']:
        result_text += "• Общая тема: Холодная\n"
    else:
        result_text += "• Общая тема: Смешанная\n"

    return result_text