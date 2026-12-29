"""Shows the live window on a phone in the same Wi-Fi. Start it with phone.bat.

The page can only be watched: it sends pictures of that one window, never the rest
of the screen, and there is nothing in it that could control the computer. The address
contains a secret code, so others in the same network do not find it by accident.
"""
import ctypes
import secrets
import socket
import struct
import sys
import threading
import time
import zlib
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

WINDOW = "Robo Arena - live from the training"
PORT = 8765
SHORTEST = 0.06            # seconds between two pictures, so the training stays fast
CODE = Path(__file__).with_name("phone_code.txt")      # stays the same, so the address does, too

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Robo Arena live</title>
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<style>html,body{margin:0;height:100%;overflow:hidden;background:#1b1f27;color:#e8edf3;font:16px sans-serif}
canvas{position:fixed;left:0;top:0;width:100vw;height:100vh;height:100dvh;object-fit:contain}
@media(orientation:portrait){.big canvas{width:100vh;width:100dvh;height:100vw;left:100vw;transform-origin:0 0;transform:rotate(90deg)}}
p{position:fixed;left:0;right:0;bottom:70px;text-align:center;margin:0;padding:0 20px}
button{position:fixed;right:14px;bottom:14px;padding:12px 16px;border:0;border-radius:10px;
background:#4a5568;color:#e8edf3;font:16px sans-serif}.big button{display:none}</style>
<canvas id="c"></canvas><p id="p">Loading...</p><button id="b">Full screen</button><script>
const c=document.getElementById("c"),p=document.getElementById("p"),d=document.documentElement,draw=c.getContext("2d");
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const isFull=()=>document.fullscreenElement||document.webkitFullscreenElement;
async function bigger(){d.classList.add("big");              // turns the picture on a phone held upright
  const ask=d.requestFullscreen||d.webkitRequestFullscreen;   // an iPhone does not have it
  try{if(ask)await ask.call(d);await screen.orientation.lock("landscape")}catch(e){}}
function smaller(){d.classList.remove("big");const out=document.exitFullscreen||document.webkitExitFullscreen;
  if(isFull()&&out)out.call(document)}
document.getElementById("b").onclick=bigger;c.onclick=()=>d.classList.contains("big")?smaller():bigger();
document.onfullscreenchange=()=>{if(!isFull())d.classList.remove("big")};
(async()=>{for(;;){
  if(document.hidden){await wait(500);continue}
  try{const a=await fetch("picture",{cache:"no-store"});
    if(a.status==200){const u=URL.createObjectURL(await a.blob()),i=new Image();i.src=u;await i.decode();
      if(c.width!=i.naturalWidth||c.height!=i.naturalHeight){c.width=i.naturalWidth;c.height=i.naturalHeight}
      draw.drawImage(i,0,0);URL.revokeObjectURL(u);p.textContent="";await wait(5)}   // the old one stays until here
    else{p.textContent="The live window is closed or minimized.";await wait(1000)}
  }catch(e){p.textContent="No connection to the computer.";await wait(1500)}
}})()</script></html>"""

user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
for library, name, result, *arguments in (
        (user32, "FindWindowW", wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR),
        (user32, "IsIconic", wintypes.BOOL, wintypes.HWND),
        (user32, "GetClientRect", wintypes.BOOL, wintypes.HWND, ctypes.POINTER(wintypes.RECT)),
        (user32, "GetDC", wintypes.HDC, wintypes.HWND),
        (user32, "ReleaseDC", ctypes.c_int, wintypes.HWND, wintypes.HDC),
        (user32, "PrintWindow", wintypes.BOOL, wintypes.HWND, wintypes.HDC, wintypes.UINT),
        (gdi32, "CreateCompatibleDC", wintypes.HDC, wintypes.HDC),
        (gdi32, "CreateCompatibleBitmap", wintypes.HBITMAP, wintypes.HDC, ctypes.c_int, ctypes.c_int),
        (gdi32, "SelectObject", wintypes.HGDIOBJ, wintypes.HDC, wintypes.HGDIOBJ),
        (gdi32, "DeleteObject", wintypes.BOOL, wintypes.HGDIOBJ),
        (gdi32, "DeleteDC", wintypes.BOOL, wintypes.HDC),
        (gdi32, "GetDIBits", ctypes.c_int, wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
         ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT)):
    function = getattr(library, name)
    function.restype, function.argtypes = result, arguments


def photo():
    """The inside of the live window as rows of red, green and blue, or None. It also works
    when other windows are in front, and those are never in the picture."""
    window = user32.FindWindowW(None, WINDOW)
    if not window or user32.IsIconic(window):
        return None
    size = wintypes.RECT()
    user32.GetClientRect(window, ctypes.byref(size))
    wide, high = size.right, size.bottom
    if wide < 10 or high < 10:
        return None
    screen = user32.GetDC(window)
    memory = gdi32.CreateCompatibleDC(screen)
    bitmap = gdi32.CreateCompatibleBitmap(screen, wide, high)
    before = gdi32.SelectObject(memory, bitmap)
    try:
        worked = user32.PrintWindow(window, memory, 3)       # only the inside, and everything in it
        gdi32.SelectObject(memory, before)
        header = struct.pack("<IiiHHIIiiII", 40, wide, -high, 1, 32, 0, 0, 0, 0, 0, 0)
        pixels = np.empty((high, wide, 4), np.uint8)
        worked = worked and gdi32.GetDIBits(memory, bitmap, 0, high, pixels.ctypes.data, header, 0)
    finally:
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory)
        user32.ReleaseDC(window, screen)
    return pixels[:, :, 2::-1] if worked else None


def png(pixels):
    step = -(-pixels.shape[1] // 1400)               # full screen is more than a phone can show
    pixels = pixels[::step, ::step]
    high, wide, _ = pixels.shape
    rows = np.zeros((high, 1 + 3 * wide), np.uint8)
    rows[:, 1:] = pixels.reshape(high, -1)

    def part(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", wide, high, 8, 2, 0, 0, 0))
            + part(b"IDAT", zlib.compress(rows.tobytes(), 1)) + part(b"IEND", b""))


class Camera:
    """Takes a picture only when somebody watches, and one for everybody."""

    def __init__(self):
        self.lock, self.at, self.picture = threading.Lock(), 0.0, None

    def newest(self):
        with self.lock:
            left = self.at + SHORTEST - time.perf_counter()
            if left > 0:
                time.sleep(left)
            self.at = time.perf_counter()
            pixels = photo()
            self.picture = None if pixels is None else png(pixels)
            return self.picture


def code():
    try:
        known = CODE.read_text().strip()
    except OSError:
        known = ""
    if len(known) < 8:
        known = "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(8))
        CODE.write_text(known)
    return known


SECRET, CAMERA = code(), Camera()


class Page(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30

    def do_GET(self):
        if self.path == f"/{SECRET}/":
            self.answer(200, "text/html; charset=utf-8", PAGE.encode())
        elif self.path == f"/{SECRET}/picture":
            picture = CAMERA.newest()
            self.answer(200 if picture else 503, "image/png", picture or b"")
        elif self.path == f"/{SECRET}":              # without the slash at the end
            self.send_response(301)
            self.send_header("Location", f"/{SECRET}/")
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            self.answer(404, "text/plain", b"")

    def answer(self, status, kind, data):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


def home_address():
    """The address of this computer at home. Others, such as the one of a VPN, are left out,
    because the page is only for the phone in the same Wi-Fi."""
    found = {a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    return next((a for a in sorted(found) if a.startswith("192.168.")), None)


if __name__ == "__main__":
    address = sys.argv[1] if len(sys.argv) > 1 else home_address()
    if address is None:
        raise SystemExit("No home network found. Start it with the address of this computer: phone.py <address>")
    server = ThreadingHTTPServer((address, PORT), Page)
    server.daemon_threads = True
    print("Open this on your phone, in the same Wi-Fi:")
    print(f"   http://{address}:{PORT}/{SECRET}/")
    print("Close this window to stop.", flush=True)
    server.serve_forever()
