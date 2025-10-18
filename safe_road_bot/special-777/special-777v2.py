import os
import time
import pytesseract
from PIL import Image
import requests

# Настройки устройства и Tesseract
ADB_PATH = "adb -s emulator-5574"
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
TELEGRAM_TOKEN = "8124867694:AAEAGIV48vhkfpYF9Jm7QQX0O0Ut8AjsEBk"
TELEGRAM_CHAT_IDS = ["-1003129670782"]

# Координаты и тайминги
FIELD_X, FIELD_Y = 330, 260  # стартовый тап X=330, Y=260
SEARCH_X, SEARCH_Y = 450, 1550
NUMBER_TAP_X, NUMBER_TAP_Y = 520, 520  # тап по номеру в списке
RASMIY_X, RASMIY_Y = 450, 1540         # "Rasmiylashtirishga o'tish"
CHECK_X, CHECK_Y = 60, 1426            # галочка
CONTINUE_X, CONTINUE_Y = 660, 1535
FINAL_X, FINAL_Y = 440, 1540

# Быстрые тайминги (можно подрегулировать при необходимости)
T_TAP_SHORT = 0.01
T_TAP_SHORT2 = 0.015
T_AFTER_TAP = 0.04
T_AFTER_SEARCH = 0.28

# Параметры детекции ошибки в нижней части экрана
BOTTOM_ERROR_CROP_HEIGHT = 300  # высота нижней области для поиска красного предупреждения
ERROR_RED_RATIO_THRESHOLD = 0.02  # доля "красных" пикселей для признания ошибки

# Ретраи
MAX_RETRIES_ON_ERROR = 4

SCREENSHOT_FILE = "safe_road_screen_777.png"

def send_to_telegram(text, file_path=None):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    for chat_id in TELEGRAM_CHAT_IDS:
        try:
            requests.post(url, data={'chat_id': chat_id, 'text': text})
            if file_path:
                url_photo = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
                with open(file_path, "rb") as photo:
                    requests.post(url_photo, data={'chat_id': chat_id}, files={'photo': photo})
        except Exception as ex:
            print(f"Ошибка Telegram для {chat_id}:", ex)

def crop_number_list(img):
    # область со списком номеров — та же, что и раньше
    top = 503
    bottom = 1600
    left = 129
    right = 260
    cropped = img.crop((left, top, right, bottom))
    cropped.save("cropped_safe_road_screen_777.png")
    return cropped

def adb_type_number(adb_path, field_x, field_y, num):
    # Сверхбыстрый тайпинг
    os.system(f"{adb_path} shell input tap {field_x} {field_y}")
    time.sleep(T_TAP_SHORT)
    os.system(f"{adb_path} shell input tap {field_x} {field_y}")
    time.sleep(T_TAP_SHORT)
    for ch in str(num):
        os.system(f'{adb_path} shell input text "{ch}"')
        time.sleep(T_TAP_SHORT2)

def buy_number_once(adb_path):
    """
    Выполнить одну процедуру выбора номера и попытку полного оформления.
    Возвращает локальное имя скриншота (снятое после попытки оформить).
    """
    # Нажать на номер
    os.system(f"{adb_path} shell input tap {NUMBER_TAP_X} {NUMBER_TAP_Y}")
    time.sleep(0.09)
    # Нажать "Rasmiylashtirishga o'tish"
    os.system(f"{adb_path} shell input tap {RASMIY_X} {RASMIY_Y}")
    time.sleep(0.13)
    # Поставить галочку
    os.system(f"{adb_path} shell input tap {CHECK_X} {CHECK_Y}")
    time.sleep(0.07)
    # Нажать "Продолжить"
    os.system(f"{adb_path} shell input tap {CONTINUE_X} {CONTINUE_Y}")
    time.sleep(0.13)
    # Нажать финальную кнопку
    os.system(f"{adb_path} shell input tap {FINAL_X} {FINAL_Y}")
    time.sleep(0.18)
    # Скрин после попытки оформления
    shot_name = "/sdcard/finish_buy_777.png"
    os.system(f"{adb_path} shell screencap -p {shot_name}")
    os.system(f"{adb_path} pull {shot_name} .")
    local_name = "finish_buy_777.png"
    return local_name

def detect_error_in_image(image_path):
    """
    Детект ошибки, появляющейся в нижней части экрана (красное предупреждение).
    Возвращает True если обнаружено красное предупреждение.
    Метод: анализ цветовых пикселей в нижней зоне + опционально OCR для ключевых слов.
    """
    try:
        img = Image.open(image_path).convert("RGB")
    except Exception as ex:
        print("Не удалось открыть изображение для детекции ошибки:", ex)
        return False

    w, h = img.size
    crop_top = max(0, h - BOTTOM_ERROR_CROP_HEIGHT)
    crop_bottom = h
    bottom_region = img.crop((0, crop_top, w, crop_bottom))

    # Уменьшим до небольшого размера для быстрого анализа
    small = bottom_region.resize((120, 80))
    pixels = small.getdata()

    red_count = 0
    total = 0
    for (r, g, b) in pixels:
        total += 1
        # критерий "красного" пикселя: яркий R и относительно низкие G и B
        if r > 150 and g < 120 and b < 120 and r > (g + b) * 0.7:
            red_count += 1
    red_ratio = red_count / total if total else 0
    print(f"detect_error_in_image: red_count={red_count}, total={total}, red_ratio={red_ratio:.3f}")

    if red_ratio > ERROR_RED_RATIO_THRESHOLD:
        print("Детекция: обнаружено красное предупреждение внизу экрана (по цвету).")
        return True

    # Если цветовой детектор не сработал, можно попробовать OCR на этой нижней области.
    try:
        ocr_text = pytesseract.image_to_string(bottom_region, lang='rus+eng')
        ocr_lower = ocr_text.lower()
        # ключевые слова-индикаторы ошибки (необязательные)
        keywords = ['ошиб', 'не удалось', 'failed', 'повтор', 'попроб', 'error']
        for kw in keywords:
            if kw in ocr_lower:
                print(f"Детекция по OCR: найдено '{kw}' -> ошибка")
                return True
    except Exception as ex:
        print("OCR для нижней области упал:", ex)

    return False

def press_back_twice(adb_path):
    """
    Выполнить два нажатия 'назад' подряд для быстрого возврата.
    """
    os.system(f"{adb_path} shell input keyevent 4")
    time.sleep(0.08)
    os.system(f"{adb_path} shell input keyevent 4")
    time.sleep(0.12)
    # небольшая пауза чтобы UI стабилизировался
    time.sleep(0.18)
    print("Выполнены два нажатия 'Назад'.")

def attempt_buy_with_retries(adb_path, max_retries=MAX_RETRIES_ON_ERROR):
    """
    Выполнить оформление и при обнаружении нижнего красного предупреждения
    выполнить сразу два 'назад' и повторить попытку, до max_retries раз.
    Возвращает (success: bool, last_shot_filename: str).
    """
    last_shot = None
    for attempt in range(1, max_retries + 1):
        print(f"Оформление: попытка {attempt} из {max_retries}...")
        last_shot = buy_number_once(adb_path)
        time.sleep(0.12)
        has_error = detect_error_in_image(last_shot)
        if not has_error:
            print("Оформление прошло без нижнего предупреждения.")
            return True, last_shot
        # Обнаружено предупреждение — делаем два 'назад' и повторяем быстро
        send_to_telegram(f"⚠️ [777] Обнаружено предупреждение после оформления (попытка {attempt}). Делаю 2x 'назад' и повторяю...")
        print("Обнаружено предупреждение — выполняю два 'назад' и повторяю оформление.")
        press_back_twice(adb_path)
        # небольшая пауза перед следующей попыткой, чтобы экран успел вернуться
        time.sleep(0.25)
    # Если дошли сюда — все попытки не увенчались успехом
    print("Все попытки оформления исчерпаны — операция не удалась.")
    return False, last_shot

def main():
    print("Бот SafeRoad (777) с двухкратным 'назад' при ошибке запущен (эмулятор 5574).")
    send_to_telegram("Бот SafeRoad (777) запущен (повтор при ошибке: 2x back).")
    num = '777'
    while True:
        print(f"\n=== Поиск по шаблону: {num} ===")
        adb_type_number(ADB_PATH, FIELD_X, FIELD_Y, num)
        time.sleep(T_AFTER_TAP)
        os.system(f"{ADB_PATH} shell input tap {SEARCH_X} {SEARCH_Y}")
        time.sleep(T_AFTER_SEARCH)
        os.system(f"{ADB_PATH} shell screencap -p /sdcard/{SCREENSHOT_FILE}")
        os.system(f"{ADB_PATH} pull /sdcard/{SCREENSHOT_FILE} .")
        try:
            img = Image.open(SCREENSHOT_FILE)
            cropped = crop_number_list(img)
            ocr_text = pytesseract.image_to_string(cropped, lang='eng')
            print("\n--- OCR (обрезанная область) ---\n", ocr_text, "\n--- Конец OCR ---\n")
            if ocr_text.strip():
                send_to_telegram(f"🔥 [777] Найдено что-то после поиска, начинаю оформление...")
                success, final_shot = attempt_buy_with_retries(ADB_PATH, max_retries=MAX_RETRIES_ON_ERROR)
                if success:
                    send_to_telegram("✅ Оформление завершено успешно! Скриншот прилагается.", file_path=final_shot)
                    print("Оформление успешно завершено — выхожу.")
                    break
                else:
                    send_to_telegram("❌ Оформление не удалось после всех попыток. Требуется ручная проверка.", file_path=final_shot)
                    print("Оформление не удалось — выхожу.")
                    break
            else:
                print("OCR пустой, продолжаем поиск...")
        except Exception as ex:
            print("Ошибка чтения/обработки скрина:", ex)
        time.sleep(T_AFTER_TAP)

if __name__ == "__main__":
    main()