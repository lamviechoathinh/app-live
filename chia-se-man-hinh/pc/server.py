import ctypes, io, secrets, socket, time, tkinter as tk
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlparse, parse_qs
import mss
from PIL import Image, ImageDraw, ImageTk

PORT = 8765
PIN = f"{secrets.randbelow(1000000):06d}"
cfg = {"monitor": 1, "quality": 60, "size": 1280, "paused": False}
frame, preview, last_seen, fails, error = b"", None, 0.0, 0, ""

PAGE = """<!doctype html><meta name=viewport content="width=device-width">
<body style="margin:0;background:#111"><img id=v style="width:100vw;height:100vh;object-fit:contain">
<script>function n(){var i=new Image();i.onload=function(){v.src=i.src;setTimeout(n,50)};
i.onerror=function(){setTimeout(n,1000)};i.src="/frame?pin=%s&t="+Date.now()}n()</script>"""

def capture():
    global frame, preview, error
    while True:
        try:
            with mss.mss() as sct:
                while True:
                    start = time.time()
                    if not cfg["paused"]:
                        shot = sct.grab(sct.monitors[min(cfg["monitor"], len(sct.monitors) - 1)])
                        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
                        img.thumbnail((cfg["size"], cfg["size"]))
                        buf = io.BytesIO()
                        img.save(buf, "JPEG", quality=cfg["quality"])
                        frame, error = buf.getvalue(), ""
                        small = img.copy()
                        small.thumbnail((400, 230))
                        preview = small
                    time.sleep(max(0.01, 0.066 - (time.time() - start)))
        except Exception as e:
            error = str(e)
            time.sleep(1)

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        global fails, last_seen
        url = urlparse(self.path)
        if fails >= 10 or parse_qs(url.query).get("pin", [""])[0] != PIN:
            fails += 1
            return self.send_error(403)
        if url.path == "/frame":
            data, kind = frame, "image/jpeg"
            last_seen = time.time()
        else:
            data, kind = (PAGE % PIN).encode(), "text/html"
        try:
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        except OSError:
            pass

def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)  # không cho tắt màn hình
except Exception:
    pass

server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
Thread(target=server.serve_forever, daemon=True).start()
Thread(target=capture, daemon=True).start()

BG, FG, BLUE = "#111827", "#f9fafb", "#2563eb"
root = tk.Tk()
root.title("ScreenLink")
root.configure(bg=BG, padx=24, pady=16)
logo = Image.new("RGBA", (64, 64))
d = ImageDraw.Draw(logo)
d.rounded_rectangle((0, 0, 63, 63), 14, fill=BLUE)
d.rounded_rectangle((12, 15, 52, 41), 3, outline="white", width=4)
d.line((22, 50, 42, 50), fill="white", width=4)
icon = ImageTk.PhotoImage(logo)
root.iconphoto(True, icon)

def label(text="", size=11):
    w = tk.Label(root, text=text, bg=BG, fg=FG, font=("Segoe UI", size))
    w.pack(pady=3)
    return w

tk.Label(root, image=icon, text="  ScreenLink", compound="left", bg=BG, fg=FG, font=("Segoe UI", 20, "bold")).pack()
label(f"IP: {local_ip()}     PIN: {PIN}", 16)
status = label()
view = tk.Label(root, bg="black")
view.pack(pady=8)

def button(text, cmd):
    b = tk.Button(root, text=text, command=cmd, bg=BLUE, fg="white", relief="flat", font=("Segoe UI", 11), width=30)
    b.pack(pady=3)
    return b

def pause():
    cfg["paused"] = not cfg["paused"]
    pause_btn.config(text="Tiếp tục chia sẻ" if cfg["paused"] else "Tạm dừng")

def next_monitor():
    with mss.mss() as sct:
        cfg["monitor"] = cfg["monitor"] % (len(sct.monitors) - 1) + 1

def copy_link():
    root.clipboard_clear()
    root.clipboard_append(f"http://{local_ip()}:{PORT}/?pin={PIN}")

def set_quality(name):
    cfg["quality"], cfg["size"] = {"Mượt": (40, 960), "Cân bằng": (60, 1280), "Nét": (80, 1920)}[name]

pause_btn = button("Tạm dừng", pause)
button("Đổi màn hình", next_monitor)
button("Sao chép link xem", copy_link)
choice = tk.StringVar(value="Cân bằng")
tk.OptionMenu(root, choice, "Mượt", "Cân bằng", "Nét", command=set_quality).pack(pady=3)

def tick():
    if preview:
        view.photo = ImageTk.PhotoImage(preview)
        view.config(image=view.photo)
    on = time.time() - last_seen < 3
    status.config(text="Lỗi chụp màn hình: " + error if error else "● Điện thoại đang xem" if on else "○ Chờ điện thoại kết nối")
    root.after(300, tick)

tick()
root.mainloop()
