import os
import time
import pytesseract
from PIL import Image
import requests

# ====== Настройки (подставь своё если нужно) ======
ADB_PATH = "adb -s emulator-5578"
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

# Телеграм-бот (у тебя обновлённый)
TELEGRAM_TOKEN = "7981301315:AAEGnew36NTKG6g6jDZfBYEe8hSoVgXVwgI"
TELEGRAM_CHAT_IDS = ["-1003046311993"]

# Шаблон/номер который ищем и оформляем
PATTERN = "O707OA"

# Координаты (подгони под своё приложение/эмулятор)
FIELD_X, FIELD_Y = 220, 260      # поле ввода шаблона
SEARCH_X, SEARCH_Y = 450, 1550   # кнопка поиска
NUMBER_TAP_X, NUMBER_TAP_Y = 520, 520  # тап по найденному элементу в списке
RASMIY_X, RASMIY_Y = 450, 1540   # "Rasmiylashtirishga o'tish"
CHECK_X, CHECK_Y = 60, 1426      # галочка
CONTINUE_X, CONTINUE_Y = 660, 1535
FINAL_X, FINAL_Y = 440, 1540

# Файлы
SCREENSHOT_FILE = "safe_road_screen_o707oa.png"
CROPPED_FILE = "cropped_safe_road_screen_o707oa.png"
AFTER_ATTEMPT_SHOT = "finish_buy_o707oa.png"

# ====== Тонкая настройка скорости (как ты прислал) ======
T_TAP_SHORT = 0.06           # пауза после тапа по полю для фокуса
T_BETWEEN_KEY_PRESS = 0.04   # пауза между вводом символов (посимвольно)
T_AFTER_TAP = 0.28           # пауза перед нажатием поиска
T_AFTER_SEARCH = 1.0         # ожидание после нажатия поиска перед скрином

# Параметры детекции ошибки в нижней части экрана
BOTTOM_ERROR_CROP_HEIGHT = 300
ERROR_RED_RATIO_THRESHOLD = 0.02

# Ретраи
MAX_RETRIES_ON_ERROR = 4

def send_to_telegram(text, file_path=None):
    base = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
    for chat_id in TELEGRAM_CHAT_IDS:
        try:
            requests.post(f"{base}/sendMessage", data={"chat_id": chat_id, "text": text})
            if file_path and os.path.exists(file_path):
                with open(file_path, "rb") as ph:
                    requests.post(f"{base}/sendPhoto", data={"chat_id": chat_id}, files={"photo": ph})
        except Exception as ex:
            print("Ошибка Telegram:", ex)

def crop_number_list(img):
    # Область со списком номеров — подогнана под предыдущие скрипты
    left, top, right, bottom = 129, 503, 260, 1600
    cropped = img.crop((left, top, right, bottom))
    cropped.save(CROPPED_FILE)
    return cropped

def take_screenshot(adb_path, remote_path, local_path):
    try:
        os.system(f'{adb_path} shell screencap -p {remote_path}')
        os.system(f'{adb_path} pull {remote_path} {local_path} >/dev/null 2>&1')
        time.sleep(0.08)
        return os.path.exists(local_path)
    except Exception as ex:
        print("screencap/pull error:", ex)
        return False

def adb_type_number(adb_path, field_x, field_y, num):
    """
    Надёжный быстрый тайпинг: фокусируем поле (два тапа), затем вводим посимвольно
    с небольшой паузой T_BETWEEN_KEY_PRESS (значение от тебя).
    """
    os.system(f'{adb_path} shell input tap {field_x} {field_y}')
    time.sleep(T_TAP_SHORT)
    os.system(f'{adb_path} shell input tap {field_x} {field_y}')
    time.sleep(T_TAP_SHORT)
    for ch in str(num):
        safe_ch = str(ch).replace('"', '\\"')
        os.system(f'{adb_path} shell input text "{safe_ch}"')
        time.sleep(T_BETWEEN_KEY_PRESS)

def buy_number_once(adb_path):
    """
    Одна стандартная попытка оформления: тап по номеру -> rasmiy -> чек -> продолжить -> финал.
    Скриншот снимается после финального тапа.
    """
    os.system(f"{adb_path} shell input tap {NUMBER_TAP_X} {NUMBER_TAP_Y}")
    time.sleep(0.4)
    os.system(f"{adb_path} shell input tap {RASMIY_X} {RASMIY_Y}")
    time.sleep(0.6)
    os.system(f"{adb_path} shell input tap {CHECK_X} {CHECK_Y}")
    time.sleep(0.3)
    os.system(f"{adb_path} shell input tap {CONTINUE_X} {CONTINUE_Y}")
    time.sleep(0.6)
    os.system(f"{adb_path} shell input tap {FINAL_X} {FINAL_Y}")
    time.sleep(0.8)
    remote = f"/sdcard/{AFTER_ATTEMPT_SHOT}"
    os.system(f"{adb_path} shell screencap -p {remote}")
    os.system(f"{adb_path} pull {remote} .")
    return AFTER_ATTEMPT_SHOT

def detect_error_in_image(image_path):
    """
    Детект ошибки в нижней части экрана: быстрый цветовой анализ + fallback OCR.
    """
    try:
        img = Image.open(image_path).convert("RGB")
    except Exception as ex:
        print("Не удалось открыть изображение для детекции ошибки:", ex)
        return False

    w, h = img.size
    crop_top = max(0, h - BOTTOM_ERROR_CROP_HEIGHT)
    bottom_region = img.crop((0, crop_top, w, h))

    small = bottom_region.resize((120, 80))
    pixels = small.getdata()

    red_count = 0
    total = 0
    for (r, g, b) in pixels:
        total += 1
        if r > 150 and g < 120 and b < 120 and r > (g + b) * 0.7:
            red_count += 1
    red_ratio = red_count / total if total else 0
    print(f"detect_error_in_image: red_ratio={red_ratio:.3f}")

    if red_ratio > ERROR_RED_RATIO_THRESHOLD:
        return True

    # Фоллбэк: OCR нижней области
    try:
        ocr_text = pytesseract.image_to_string(bottom_region, lang='rus+eng')
        if ocr_text and any(k in ocr_text.lower() for k in ["ошиб", "не удалось", "повтор", "failed", "error"]):
            return True
    except Exception:
        pass

    return False

def press_back_twice(adb_path):
    os.system(f"{adb_path} shell input keyevent 4")
    time.sleep(0.12)
    os.system(f"{adb_path} shell input keyevent 4")
    time.sleep(0.2)
    time.sleep(0.25)

def attempt_buy_with_retries(adb_path, max_retries=MAX_RETRIES_ON_ERROR):
    """
    Повторять оформление: при ошибке делать 2x BACK и повторять до max_retries.
    """
    last_shot = None
    for attempt in range(1, max_retries + 1):
        print(f"Оформление {PATTERN}: попытка {attempt}/{max_retries}")
        last_shot = buy_number_once(adb_path)
        time.sleep(0.3)
        if not os.path.exists(last_shot):
            print("Не удалось получить скрин после попытки оформления.")
            continue
        has_error = detect_error_in_image(last_shot)
        if not has_error:
            print("Оформление прошло без предупреждений.")
            return True, last_shot
        send_to_telegram(f"⚠️ [{PATTERN}] Обнаружено предупреждение при оформлении (попытка {attempt}). Делаю 2x BACK и повторяю...")
        press_back_twice(adb_path)
        time.sleep(0.5)
    print("Все попытки оформления исчерпаны.")
    return False, last_shot

def main():
    print(f"Бот SafeRoad (автооформление {PATTERN}) запущен на {ADB_PATH}")
    send_to_telegram(f"Бот SafeRoad (автооформление {PATTERN}) запущен на {ADB_PATH}")

    while True:
        try:
            print(f"\n=== Поиск по шаблону: {PATTERN} ===")
            adb_type_number(ADB_PATH, FIELD_X, FIELD_Y, PATTERN)
            time.sleep(T_AFTER_TAP)
            os.system(f"{ADB_PATH} shell input tap {SEARCH_X} {SEARCH_Y}")
            time.sleep(T_AFTER_SEARCH)

            # Скрин и OCR
            os.system(f"{ADB_PATH} shell screencap -p /sdcard/{SCREENSHOT_FILE}")
            os.system(f"{ADB_PATH} pull /sdcard/{SCREENSHOT_FILE} .")
            try:
                img = Image.open(SCREENSHOT_FILE)
                cropped = crop_number_list(img)
                ocr_text = pytesseract.image_to_string(cropped, lang='eng')
                print("\n--- OCR (обрезанная область) ---\n", ocr_text, "\n--- Конец OCR ---\n")
                if ocr_text.strip():
                    send_to_telegram(f"🔥 [{PATTERN}] Найдено что-то после поиска, начинаю оформление...")
                    success, final_shot = attempt_buy_with_retries(ADB_PATH, max_retries=MAX_RETRIES_ON_ERROR)
                    if success:
                        send_to_telegram(f"✅ Оформление {PATTERN} завершено успешно! Скриншот прилагается.", file_path=final_shot)
                        print("Оформление успешно завершено — выхожу.")
                        break
                    else:
                        send_to_telegram(f"❌ Оформление {PATTERN} не удалось после всех попыток. Требуется ручная проверка.", file_path=final_shot)
                        print("Оформление не удалось — выхожу.")
                        break
                else:
                    print("OCR пустой, продолжаем поиск...")
            except Exception as ex:
                print("Ошибка чтения/обработки скрина:", ex)
        except Exception as ex:
            print("Ошибка в основном цикле:", ex)
        time.sleep(T_AFTER_TAP)

if __name__ == "__main__":
    main()