import base64
import hashlib
import re
import time
import urllib.parse
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="CyberDecoder Ultimate API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class DecodeRequest(BaseModel):
    text: str
    mode: str  # "auto", "base64", "hex", "binary", "morse", "url", "caesar", "rot13", "atbash", "vigenere"
    key: Optional[str] = ""

# База данных популярных паролей для брутфорса хэшей
COMMON_PASSWORDS = ["123456", "password", "admin", "qwerty", "123456789", "12345", "12345678", "111111", "1234567", "secret"]
HASH_DICTIONARY = {}
for pwd in COMMON_PASSWORDS:
    HASH_DICTIONARY[hashlib.md5(pwd.encode()).hexdigest()] = pwd
    HASH_DICTIONARY[hashlib.sha1(pwd.encode()).hexdigest()] = pwd
    HASH_DICTIONARY[hashlib.sha256(pwd.encode()).hexdigest()] = pwd

MORSE_DICT = {
    '.-': 'A', '-...': 'B', '-.-.': 'C', '-..': 'D', '.': 'E', '..-.': 'F', '--.': 'G', '....': 'H',
    '..': 'I', '.---': 'J', '-.-': 'K', '.-..': 'L', '--': 'M', '-.': 'N', '---': 'O', '.--.': 'P',
    '--.-': 'Q', '.-.': 'R', '...': 'S', '-': 'T', '..-': 'U', '...-': 'V', '.--': 'W', '-..-': 'X',
    '-.--': 'Y', '--..': 'Z', '-----': '0', '.----': '1', '..---': '2', '...--': '3', '....-': '4',
    '.....': '5', '-....': '6', '--...': '7', '---..': '8', '----.': '9', '-..-.': '/', '---...': ':',
    '-....-': '-', '.-.-.-': '.'
}

def decode_morse(text: str) -> str:
    words = text.strip().split('   ')  # Тройной пробел между словами
    decoded_words = []
    for word in words:
        chars = word.split(' ')
        decoded_chars = [MORSE_DICT.get(c, '?') for c in chars if c]
        decoded_words.append("".join(decoded_chars))
    return " ".join(decoded_words)

def decode_binary(text: str) -> str:
    clean = re.sub(r'[^01]', ' ', text).split()
    return "".join(chr(int(b, 2)) for b in clean if len(b) <= 8)

def atbash_cipher(text: str) -> str:
    res = []
    for c in text:
        if 'a' <= c <= 'z': res.append(chr(ord('z') - (ord(c) - ord('a'))))
        elif 'A' <= c <= 'Z': res.append(chr(ord('Z') - (ord(c) - ord('A'))))
        elif 'а' <= c <= 'я': res.append(chr(ord('я') - (ord(c) - ord('а'))))
        elif 'А' <= c <= 'Я': res.append(chr(ord('Я') - (ord(c) - ord('А'))))
        else: res.append(c)
    return "".join(res)

def caesar_cipher(text: str, shift: int) -> str:
    result = []
    for char in text:
        if 'a' <= char <= 'z': result.append(chr((ord(char) - ord('a') - shift) % 26 + ord('a')))
        elif 'A' <= char <= 'Z': result.append(chr((ord(char) - ord('A') - shift) % 26 + ord('A')))
        elif 'а' <= char <= 'я': result.append(chr((ord(char) - ord('а') - shift) % 32 + ord('а')))
        elif 'А' <= char <= 'Я': result.append(chr((ord(char) - ord('А') - shift) % 32 + ord('А')))
        else: result.append(char)
    return "".join(result)

def brute_force_caesar(text: str):
    best_shift = 0
    max_score = -1
    frequent_chars = {'о', 'е', 'а', 'e', 't', 'a', ' ', ','}
    for shift in range(1, 34):
        current_decode = caesar_cipher(text, shift)
        score = sum(1 for char in current_decode.lower() if char in frequent_chars)
        if score > max_score:
            max_score, best_shift = score, shift
    return best_shift, caesar_cipher(text, best_shift)

def vigenere_decode(text: str, key: str) -> str:
    if not key:
        return text
    key = key.lower()
    result = []
    key_idx = 0
    for char in text:
        if 'a' <= char <= 'z':
            shift = ord(key[key_idx % len(key)]) - ord('a')
            result.append(chr((ord(char) - ord('a') - shift) % 26 + ord('a')))
            key_idx += 1
        elif 'A' <= char <= 'Z':
            shift = ord(key[key_idx % len(key)]) - ord('a')
            result.append(chr((ord(char) - ord('A') - shift) % 26 + ord('A')))
            key_idx += 1
        else:
            result.append(char)
    return "".join(result)

def detect_and_decode(text: str):
    t_strip = text.strip()
    
    # Хэши
    if re.match(r"^[0-9a-fA-F]+$", t_strip) and len(t_strip) in [32, 40, 64]:
        algo_name = "MD5" if len(t_strip) == 32 else "SHA-1" if len(t_strip) == 40 else "SHA-256"
        cracked = HASH_DICTIONARY.get(t_strip.lower())
        if cracked:
            return {"method": f"Хэш {algo_name} (ВЗЛОМАН ПО СЛОВАРЮ)", "result": f"[Успешный подбор!]\nТип хэша: {algo_name}\nРеальное значение пароля: {cracked}"}
        return {"method": f"Хэш {algo_name}", "result": f"Обнаружен хэш {algo_name}.\nВ словаре совпадений нет. Прямая расшифровка математически невозможна."}

    # URL
    if "%" in t_strip and re.match(r"^[A-Za-z0-9%_\.\-]+$", t_strip):
        return {"method": "URL Decode", "result": urllib.parse.unquote(text)}

    # Morse
    if re.match(r"^[.\- /]+$", t_strip) and ('.' in t_strip or '-' in t_strip):
        return {"method": "Азбука Морзе", "result": decode_morse(t_strip)}

    # Binary
    if re.match(r"^[01 ]+$", t_strip) and len(t_strip.replace(" ", "")) >= 8:
        try:
            return {"method": "Двоичный код", "result": decode_binary(t_strip)}
        except: pass

    # Hex
    if re.match(r"^[0-9a-fA-F]+$", t_strip) and len(t_strip) % 2 == 0 and len(t_strip) > 4:
        try:
            return {"method": "Hexadecimal код", "result": bytes.fromhex(t_strip).decode("utf-8")}
        except: pass

    # Base64
    if re.match(r"^[A-Za-z0-9+/]+={0,2}$", t_strip) and len(t_strip) % 4 == 0 and len(t_strip) > 4:
        try:
            return {"method": "Base64", "result": base64.b64decode(t_strip).decode("utf-8")}
        except: pass

    # Цезарь автоподбор
    if any(c.isalpha() for c in t_strip):
        shift, decoded = brute_force_caesar(text)
        if decoded != text:
            return {"method": f"Шифр Цезаря (Автоподбор, сдвиг {shift})", "result": decoded}

    return {"method": "Не определено (Обычный текст)", "result": text}

@app.post("/api/decode")
async def decode_text(request: DecodeRequest):
    start_time = time.time()
    raw_text, mode, key = request.text, request.mode, request.key
    method_used, result = "Неизвестно", ""

    try:
        if mode == "auto":
            analysis = detect_and_decode(raw_text)
            method_used, result = analysis["method"], analysis["result"]
        elif mode == "base64":
            method_used, result = "Base64 (Принудительно)", base64.b64decode(raw_text).decode("utf-8")
        elif mode == "hex":
            method_used, result = "Hex (Принудительно)", bytes.fromhex(raw_text).decode("utf-8")
        elif mode == "binary":
            method_used, result = "Двоичный код (Принудительно)", decode_binary(raw_text)
        elif mode == "morse":
            method_used, result = "Азбука Морзе (Принудительно)", decode_morse(raw_text)
        elif mode == "url":
            method_used, result = "URL Декодирование", urllib.parse.unquote(raw_text)
        elif mode == "caesar":
            shift = int(key) if key.isdigit() else 0
            if shift == 0:
                shift, decoded = brute_force_caesar(raw_text)
                method_used, result = f"Шифр Цезаря (Авто-брутфорс, сдвиг {shift})", decoded
            else:
                method_used, result = f"Шифр Цезаря (Ручной сдвиг {shift})", caesar_cipher(raw_text, shift)
        elif mode == "rot13":
            method_used, result = "ROT13", caesar_cipher(raw_text, 13)
        elif mode == "atbash":
            method_used, result = "Шифр Атбаш", atbash_cipher(raw_text)
        elif mode == "vigenere":
            if not key: raise HTTPException(status_code=400, detail="Нужен ключ")
            method_used, result = f"Шифр Виженера (Ключ: {key})", vigenere_decode(raw_text, key)
        else:
            raise HTTPException(status_code=400, detail="Неверный режим")
    except Exception:
        return {"success": False, "error": "Ошибка обработки формата.", "elapsed_time": f"{(time.time() - start_time):.5f} сек"}

    return {"success": True, "method": method_used, "result": result, "elapsed_time": f"{(time.time() - start_time):.5f} сек"}