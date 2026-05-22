import cv2
import numpy as np
from aiogram import Router, types
from aiogram.filters import Command
from PIL import Image
import io

router = Router()


# Загружаем эталонные изображения цифр (встроенные в OpenCV)
# Используем встроенный классификатор, который уже обучен

@router.message(Command("num"))
async def cmd_num(message: types.Message):
    if not message.photo:
        await message.answer("❌ Пожалуйста, отправьте фото с подписью /num")
        return

    photo = message.photo[-1]
    await message.bot.send_chat_action(message.chat.id, "typing")

    try:
        file = await message.bot.get_file(photo.file_id)
        image_data = await message.bot.download_file(file.file_path)
        image = Image.open(io.BytesIO(image_data.read()))

        result = await recognize_number(image)
        await message.answer(result)

    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)[:100]}")


async def recognize_number(image: Image.Image) -> str:
    # PIL -> OpenCV
    img_array = np.array(image)
    if len(img_array.shape) == 3:
        img_gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    else:
        img_gray = img_array

    h, w = img_gray.shape

    # Переводим в чёрно-белое (инвертируем если фон светлый)
    _, thresh = cv2.threshold(img_gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # Если белых пикселей больше 50%, значит инвертировали неправильно
    white_pixels = np.sum(thresh > 0)
    total_pixels = thresh.size
    if white_pixels > total_pixels * 0.5:
        thresh = cv2.bitwise_not(thresh)

    # Находим контуры
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if not contours:
        return "🔢 Число не найдено"

    # Сортируем контуры слева направо
    boxes = []
    for cnt in contours:
        x, y, cw, ch = cv2.boundingRect(cnt)
        area = cv2.contourArea(cnt)

        # Фильтруем слишком мелкие и слишком большие
        if area > 50 and cw > 5 and ch > 10:
            boxes.append((x, y, cw, ch))

    if not boxes:
        return "🔢 Число не найдено"

    boxes.sort(key=lambda b: b[0])

    # Группируем близкие боксы (цифры одного числа)
    groups = []
    current_group = [boxes[0]]

    for i in range(1, len(boxes)):
        prev = boxes[i - 1]
        curr = boxes[i]
        gap = curr[0] - (prev[0] + prev[2])

        # Если промежуток маленький и на одной высоте — та же группа
        if gap < max(prev[2], curr[2]) * 0.8 and abs(curr[1] - prev[1]) < max(prev[3], curr[3]) * 0.5:
            current_group.append(curr)
        else:
            groups.append(current_group)
            current_group = [curr]

    groups.append(current_group)

    # Распознаём каждую группу
    results = []

    for group in groups:
        # Объединяем боксы группы
        x_min = min(b[0] for b in group)
        y_min = min(b[1] for b in group)
        x_max = max(b[0] + b[2] for b in group)
        y_max = max(b[1] + b[3] for b in group)

        # Вырезаем число
        roi = thresh[y_min:y_max, x_min:x_max]

        # Распознаём цифры в ROI
        digits = recognize_digits_in_roi(roi)
        if digits:
            results.append("".join(digits))

    if not results:
        return "🔢 Не удалось распознать"
    elif len(results) == 1:
        return f"🔢 Число: **{results[0]}**"
    else:
        return f"🔢 Найдены числа: **{', '.join(results)}**"


def recognize_digits_in_roi(roi: np.ndarray) -> list:
    """Распознаёт цифры в выделенной области"""

    h, w = roi.shape

    # Если ROI узкий — это одна цифра
    if w < h * 1.5:
        digit = classify_by_features(roi)
        return [digit]

    # Разделяем на отдельные цифры
    # Ищем вертикальные проекции
    col_sums = np.sum(roi > 0, axis=0)

    # Находим промежутки
    digits = []
    in_digit = False
    start = 0

    for x in range(w):
        if col_sums[x] > 0 and not in_digit:
            in_digit = True
            start = x
        elif col_sums[x] == 0 and in_digit:
            in_digit = False
            if x - start > 5:  # Минимальная ширина цифры
                digit_roi = roi[:, start:x]
                digit = classify_by_features(digit_roi)
                digits.append(digit)

    if in_digit:
        digit_roi = roi[:, start:]
        if w - start > 5:
            digit = classify_by_features(digit_roi)
            digits.append(digit)

    return digits if digits else [classify_by_features(roi)]


def classify_by_features(roi: np.ndarray) -> str:
    """Классифицирует цифру по признакам"""

    h, w = roi.shape

    # Находим контуры внутри ROI
    contours, _ = cv2.findContours(roi, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)

    # Считаем отверстия (внутренние контуры)
    holes = 0
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area > 20:
            # Проверяем, внутренний ли это контур
            x, y, cw, ch = cv2.boundingRect(cnt)
            # Если контур не касается краёв — это дырка
            if x > 1 and y > 1 and x + cw < w - 1 and y + ch < h - 1:
                holes += 1

    # Соотношение сторон
    ratio = w / h if h > 0 else 0

    # Заполненность
    total_white = np.sum(roi > 0)
    total = roi.size
    density = total_white / total

    # Делим на 9 зон (3x3)
    zone_h = h // 3
    zone_w = w // 3
    zones = []
    for i in range(3):
        for j in range(3):
            zone = roi[i * zone_h:(i + 1) * zone_h, j * zone_w:(j + 1) * zone_w]
            if zone.size > 0:
                zones.append(np.sum(zone > 0) / zone.size)
            else:
                zones.append(0)

    # Признаки зон
    top_left, top_center, top_right = zones[0], zones[1], zones[2]
    mid_left, mid_center, mid_right = zones[3], zones[4], zones[5]
    bot_left, bot_center, bot_right = zones[6], zones[7], zones[8]

    # === КЛАССИФИКАЦИЯ ===

    # 8 — две дырки
    if holes == 2:
        return "8"

    # 0 — одна дырка, рамка со всех сторон
    if holes == 1:
        # 0 — равномерная рамка
        if top_center > 0.3 and bot_center > 0.3 and mid_left > 0.3 and mid_right > 0.3:
            return "0"
        # 4 — левая сторона, перекладина посередине
        if mid_left > 0.3 and mid_center > 0.3:
            return "4"
        # 6 — отверстие снизу
        if bot_center < 0.3 and mid_right > 0.3:
            return "6"
        # 9 — отверстие сверху
        if top_center < 0.3 and mid_right > 0.3:
            return "9"
        return "0"

    # 1 — узкая
    if ratio < 0.5:
        return "1"

    # 7 — верхняя перекладина
    if top_center > 0.4 and bot_center < 0.2 and mid_center < 0.3:
        return "7"

    # 2 — зигзаг: верх, правый верх, середина, левый низ, низ
    if top_center > 0.3 and mid_right > 0.2 and bot_center > 0.3 and bot_left < 0.3:
        return "2"

    # 3 — три перекладины
    if top_center > 0.3 and mid_center > 0.3 and bot_center > 0.3:
        return "3"

    # 5 — верх, левый верх, середина, правый низ, низ
    if top_center > 0.3 and mid_left > 0.2 and bot_center > 0.3:
        return "5"

    # Ничего не подошло
    return "?"