import os
import time
import pytesseract
from PIL import Image
import requests

ADB_PATH = "adb -s emulator-5562"
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
TELEGRAM_TOKEN = "8124867694:AAEAGIV48vhkfpYF9Jm7QQX0O0Ut8AjsEBk"
TELEGRAM_CHAT_IDS = ["-1003129670782"]
FIELD_X, FIELD_Y = 330, 260
SEARCH_X, SEARCH_Y = 450, 1550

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
    width, height = img.size
    top = 503
    bottom = 1600
    left = 129
    right = 260
    cropped = img.crop((left, top, right, bottom))
    cropped.save("cropped_safe_road_screen_777.png")
    return cropped

def adb_type_number(adb_path, field_x, field_y, num):
    os.system(f"{adb_path} shell input tap {field_x} {field_y}")
    time.sleep(0.2)
    os.system(f"{adb_path} shell input tap {field_x} {field_y}")
    time.sleep(0.5)
    for ch in str(num):
        os.system(f'{adb_path} shell input text "{ch}"')
        time.sleep(0.22)

def buy_number_procedure(adb_path):
    # Нажать на номер
    os.system(f"{adb_path} shell input tap 520 520")
    time.sleep(1)
    # Нажать "Rasmiylashtirishga o'tish"
    os.system(f"{adb_path} shell input tap 450 1540")
    time.sleep(1.2)
    # Поставить галочку
    os.system(f"{adb_path} shell input tap 60 1426")
    time.sleep(0.7)
    # Нажать "Продолжить"
    os.system(f"{adb_path} shell input tap 660 1535")
    time.sleep(1.2)
    # Нажать финальную кнопку
    os.system(f"{adb_path} shell input tap 440 1540")
    time.sleep(1.5)
    # Скрин после покупки
    os.system(f"{adb_path} shell screencap -p /sdcard/finish_buy_777.png")
    os.system(f"{adb_path} pull /sdcard/finish_buy_777.png .")
    print("Покупка завершена, скриншот сохранён.")
    return "finish_buy_777.png"

def main():
    print("Бот SafeRoad (только 777, с автооформлением) запущен!")
    send_to_telegram("Бот SafeRoad (только 777, с автооформлением) запущен!")
    num = '777'
    while True:
        print(f"\n=== Быстрый поиск по шаблону: {num} ===")
        adb_type_number(ADB_PATH, FIELD_X, FIELD_Y, num)
        time.sleep(0.6)
        os.system(f"{ADB_PATH} shell input tap {SEARCH_X} {SEARCH_Y}")
        time.sleep(2.8)
        os.system(f"{ADB_PATH} shell screencap -p /sdcard/{SCREENSHOT_FILE}")
        os.system(f"{ADB_PATH} pull /sdcard/{SCREENSHOT_FILE} .")
        try:
            img = Image.open(SCREENSHOT_FILE)
            cropped = crop_number_list(img)
            ocr_text = pytesseract.image_to_string(cropped, lang='eng')
            print("\n--- OCR текст (обрезанная область) ---\n", ocr_text, "\n--- Конец OCR ---\n")
            if ocr_text.strip() and '777' in ocr_text:
                send_to_telegram(f"🔥 [777] Найден номер 777!\nПробую оформить автоматически...")
                print("Обнаружен 777 — оформляем!")
                final_screen = buy_number_procedure(ADB_PATH)
                send_to_telegram("✅ Номер 777 оформлен! Скриншот после оформления прилагается.", file_path=final_screen)
                print("Оформление завершено, выходим.")
                break  # Остановить бота
            else:
                print("777 не найден.")
        except Exception as ex:
            print("Ошибка чтения или OCR:", ex)
            continue
        time.sleep(0.5)

if __name__ == "__main__":
    main()