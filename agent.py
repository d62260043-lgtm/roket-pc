import base64
import io
import json
import os
import platform
import subprocess
import time

import mss
import pyautogui
import requests
from PIL import Image

API_KEY = "ar-UvJujXawcMgZKFvniORK7limUqjW6UwGTSD6MpHt"
API_URL = "https://api.altrouter.ai/v1/chat/completions"
MODEL = "gemini-3.1-pro"

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1


def capture_screen(max_size=1280):
    with mss.mss() as sct:
        monitor = sct.monitors[1]
        shot = sct.grab(monitor)
        img = Image.frombytes("RGB", shot.size, shot.rgb)

    w, h = img.size
    ratio = max(w, h) / float(max_size)
    if ratio > 1:
        new_w = max(1, int(w / ratio))
        new_h = max(1, int(h / ratio))
        img = img.resize((new_w, new_h), Image.LANCZOS)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=55)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return b64, img.size[0], img.size[1]


def open_app_by_name(name: str) -> bool:
    name_l = name.lower().strip()
    system = platform.system()

    synonyms = {
        "ютуб": "youtube",
        "браузер": "chrome",
        "хром": "chrome",
        "телеграм": "telegram",
        "проводник": "explorer",
        "блокнот": "notepad",
        "калькулятор": "calc",
        "настройки": "ms-settings:",
        "стим": "steam",
        "дискорд": "discord",
    }
    target = synonyms.get(name_l, name_l)

    if system == "Windows":
        candidates = {
            "chrome": "chrome",
            "youtube": "https://www.youtube.com",
            "telegram": "telegram",
            "explorer": "explorer",
            "notepad": "notepad",
            "calc": "calc",
            "steam": "steam",
            "discord": "discord",
            "cmd": "cmd",
            "powershell": "powershell",
        }
        cmd = candidates.get(target)
        if cmd:
            try:
                if cmd.startswith("http"):
                    os.startfile(cmd)
                elif cmd == "explorer":
                    subprocess.Popen(["explorer"])
                else:
                    subprocess.Popen([cmd], shell=True)
                return True
            except Exception:
                pass

        try:
            os.startfile(target)
            return True
        except Exception:
            pass

        try:
            subprocess.Popen(["cmd", "/c", "start", "", target], shell=False)
            return True
        except Exception:
            return False

    if system == "Darwin":
        try:
            subprocess.Popen(["open", "-a", target])
            return True
        except Exception:
            return False

    try:
        subprocess.Popen([target])
        return True
    except Exception:
        return False


def ask_ai(prompt: str, b64: str, w: int, h: int):
    system_prompt = f"""
Ты — ROCKET, агент управления компьютером. Отвечай ТОЛЬКО JSON без markdown.
Доступные действия:
1. Клик: {{"action":"click","x":500,"y":300}}
2. Двойной клик: {{"action":"double_click","x":500,"y":300}}
3. Правый клик: {{"action":"right_click","x":500,"y":300}}
4. Свайп/протяжка: {{"action":"drag","x1":500,"y1":500,"x2":500,"y2":800}}
5. Ввод текста: {{"action":"type","text":"привет"}}
6. Нажать клавишу: {{"action":"key","key":"enter"}}
7. Горячие клавиши: {{"action":"hotkey","keys":["ctrl","c"]}}
8. Прокрутка: {{"action":"scroll","amount":-500}}
9. Открыть приложение: {{"action":"open","name":"chrome"}}
10. Завершить: {{"action":"done"}}

Размер скриншота: {w}x{h}. Координаты указывай в пикселях этого изображения.
Если задача требует нескольких шагов — верни один шаг, я выполню и пришлю новый скриншот.
""".strip()

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                ],
            },
        ],
    }

    r = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=120,
    )
    r.raise_for_status()
    data = r.json()
    content = data["choices"][0]["message"]["content"]
    content = content.replace("```json", "").replace("```", "").strip()
    return content


def execute_action(text: str, img_w: int, img_h: int):
    start = text.find("{")
    end = text.rfind("}") + 1
    if start == -1 or end == 0:
        return {"ok": False, "error": "no json"}

    try:
        act = json.loads(text[start:end])
    except Exception as e:
        return {"ok": False, "error": f"json: {e}"}

    sw, sh = pyautogui.size()
    sx = sw / float(img_w)
    sy = sh / float(img_h)

    action = act.get("action")

    try:
        if action == "click":
            x = int(act["x"] * sx)
            y = int(act["y"] * sy)
            pyautogui.click(x, y)
        elif action == "double_click":
            x = int(act["x"] * sx)
            y = int(act["y"] * sy)
            pyautogui.doubleClick(x, y)
        elif action == "right_click":
            x = int(act["x"] * sx)
            y = int(act["y"] * sy)
            pyautogui.rightClick(x, y)
        elif action == "drag":
            x1 = int(act["x1"] * sx)
            y1 = int(act["y1"] * sy)
            x2 = int(act["x2"] * sx)
            y2 = int(act["y2"] * sy)
            pyautogui.moveTo(x1, y1)
            pyautogui.dragTo(x2, y2, duration=0.4)
        elif action == "type":
            pyautogui.typewrite(act.get("text", ""), interval=0.03)
        elif action == "key":
            pyautogui.press(act.get("key", "enter"))
        elif action == "hotkey":
            keys = act.get("keys", [])
            if keys:
                pyautogui.hotkey(*keys)
        elif action == "scroll":
            pyautogui.scroll(int(act.get("amount", 0)))
        elif action == "open":
            name = act.get("name", "")
            if not open_app_by_name(name):
                return {"ok": False, "error": f"app not found: {name}"}
        elif action == "done":
            return {"ok": True, "action": act}

        time.sleep(0.4)
        return {"ok": True, "action": act}
    except Exception as e:
        return {"ok": False, "error": str(e), "action": act}


def run_command(prompt: str):
    prompt_l = prompt.lower().strip()

    if prompt_l.startswith("открой ") or prompt_l.startswith("запусти "):
        name = prompt_l.replace("открой", "", 1).replace("запусти", "", 1).strip()
        if open_app_by_name(name):
            return {"type": "text", "text": f"✅ Открываю '{name}'"}
        return {"type": "text", "text": f"❌ Не нашёл '{name}'"}

    b64, w, h = capture_screen()
    try:
        raw = ask_ai(prompt, b64, w, h)
    except Exception as e:
        return {"type": "text", "text": f"❌ Ошибка ИИ: {e}"}

    res = execute_action(raw, w, h)
    if not res.get("ok"):
        return {"type": "text", "text": f"❌ {res.get('error')}\n\n{raw}"}

    act = res.get("action", {})
    if act.get("action") == "done":
        return {"type": "text", "text": "✅ Задача выполнена"}

    return {"type": "text", "text": f"✅ Выполнено: {json.dumps(act, ensure_ascii=False)}"}
