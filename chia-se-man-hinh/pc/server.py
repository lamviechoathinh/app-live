import io, secrets, socket, time, tkinter as tk
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlparse, parse_qs
import mss
from PIL import Image

PORT = 8765
PIN = f"{secrets.randbelow(1000000):06d}"
fails = 0

PAGE = """<!doctype html><meta name=viewport content="width=device-width">
<body style="margin:0;background:#000"><img src="/stream?pin=%s" style="width:100vw;height:100vh;object-fit:contain">"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        global fails
        url = urlparse(self.path)
        pin = parse_qs(url.query).get("pin", [""])[0]
        if fails >= 10:
            return self.send_error(429, "Restart app")
        if pin != PIN:
            fails += 1
            return self.send_error(403, "Wrong PIN")
        self.send_response(200)
        if url.path != "/stream":
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write((PAGE % PIN).encode())
            return
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f")
        self.end_headers()
        try:
            with mss.mss() as sct:
                while True:
                    start = time.time()
                    shot = sct.grab(sct.monitors[1])
                    img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
                    img.thumbnail((1280, 1280))
                    buf = io.BytesIO()
                    img.save(buf, "JPEG", quality=60)
                    data = buf.getvalue()
                    self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(data))
                    self.wfile.write(data + b"\r\n")
                    time.sleep(max(0, 1 / 20 - (time.time() - start)))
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

server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
server.daemon_threads = True
Thread(target=server.serve_forever, daemon=True).start()

root = tk.Tk()
root.title("Chia sẻ màn hình")
tk.Label(root, text=f"Địa chỉ IP: {local_ip()}\nMã PIN: {PIN}", font=("Segoe UI", 18), padx=40, pady=30).pack()
tk.Label(root, text="Đóng cửa sổ để dừng chia sẻ", pady=10).pack()
root.mainloop()
