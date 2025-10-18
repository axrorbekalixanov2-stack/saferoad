import os
import time
import pytesseract
from PIL import Image
import requests
from datetime import datetime

# Настройки
ADB_PATH = "adb -s emulator-5580"  # ← свой эмулятор!
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

TELEGRAM_TOKEN = "7981301315:AAEGnew36NTKG6g6jDZfBYEe8hSoVgXVwgI"
TELEGRAM_CHAT_IDS = ["-1003046311993"]
numbers_to_check = ['O007OA', 'O070OA', 'O707OA', 'O010OA']
FIELD_X, FIELD_Y = 220, 260
SEARCH_X, SEARCH_Y = 450, 1550

SCREENSHOT_FILE = "safe_road_screen_95.png"

# Heartbeat (статус) каждые 30 минут (в секундах)
HEARTBEAT_INTERVAL = 30 * 60

def send_to_telegram(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    for chat_id in TELEGRAM_CHAT_IDS:
        try:
            requests.post(url, data={'chat_id': chat_id, 'text': text})
        except Exception as ex:
            print(f"Ошибка Telegram для {chat_id}:", ex)

def crop_number_list(img):
    width, height = img.size
    top = 503
    bottom = 1600
    left = 129
    right = 260
    cropped = img.crop((left, top, right, bottom))
    cropped.save("cropped_safe_road_screen_95.png")
    return cropped

def adb_type_number(adb_path, field_x, field_y, num):
    os.system(f"{adb_path} shell input tap {field_x} {field_y}")
    time.sleep(0.2)
    for ch in str(num):
        os.system(f'{adb_path} shell input text "{ch}"')
        time.sleep(0.15)  # пауза между символами

def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def main():
    print("Бот SafeRoad (обычный режим) запущен!")
    send_to_telegram(f"Бот SafeRoad (обычный режим) запущен! {now_str()}")

    last_heartbeat = time.time()

    while True:
        # отправляем heartbeat каждые HEARTBEAT_INTERVAL секунд
        try:
            if time.time() - last_heartbeat >= HEARTBEAT_INTERVAL:
                hb_msg = f"⏱️ Heartbeat: бот работает — {now_str()}"
                print(hb_msg)
                send_to_telegram(hb_msg)
                last_heartbeat = time.time()
        except Exception as ex:
            print("Ошибка при отправке heartbeat:", ex)

        for num in numbers_to_check:
            print(f"\n=== Поиск по шаблону: {num} ===")
            adb_type_number(ADB_PATH, FIELD_X, FIELD_Y, num)
            time.sleep(0.6)
            os.system(f"{ADB_PATH} shell input tap {SEARCH_X} {SEARCH_Y}")
            time.sleep(1.8)
            os.system(f"{ADB_PATH} shell screencap -p /sdcard/{SCREENSHOT_FILE}")
            os.system(f"{ADB_PATH} pull /sdcard/{SCREENSHOT_FILE} .")
            try:
                img = Image.open(SCREENSHOT_FILE)
                cropped = crop_number_list(img)
                ocr_text = pytesseract.image_to_string(cropped, lang='eng')
                print("\n--- OCR текст (обрезанная область) ---\n", ocr_text, "\n--- Конец OCR ---\n")
                if ocr_text.strip():
                    send_to_telegram(f"Появился номер по запросу {num}!\n{ocr_text.strip()}")
                    print("Обнаружен номер — отправлено уведомление!")
                else:
                    print("Номеров не найдено.")
            except Exception as ex:
                print("Ошибка чтения или OCR:", ex)
                continue
            time.sleep(0.5)

        print("\nОжидание 1 секунду до следующей проверки...\n")
        time.sleep(1)

if __name__ == "__main__":
    main()