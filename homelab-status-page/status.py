# status.py - a tiny status page for your homelab. Standard library only.
import socket, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

# 1. What to check: a name, then a web address or host:port
SERVICES = [
    ("Media server", "http://127.0.0.1:8096"),
    ("File share",   "http://127.0.0.1:8081"),
    ("Git server",   "127.0.0.1:2222"),
]
CHECK_EVERY = 10  # seconds

results = {}  # name -> (is_up, response time in ms, checks, ups)

# 2. One check: is it answering?
def check(target):
    start = time.time()
    try:
        if target.startswith("http"):
            urllib.request.urlopen(target, timeout=3)
        else:
            host, port = target.split(":")
            socket.create_connection((host, int(port)), timeout=3).close()
        return True, round((time.time() - start) * 1000)
    except Exception:
        return False, None

# 3. Check everything, forever, in the background
def loop():
    while True:
        for name, target in SERVICES:
            up, ms = check(target)
            _, _, checks, ups = results.get(name, (0, 0, 0, 0))
            results[name] = (up, ms, checks + 1, ups + up)
        time.sleep(CHECK_EVERY)

# 4. The web page
class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        rows = ""
        for name, target in SERVICES:
            up, ms, checks, ups = results.get(name, (False, None, 0, 0))
            color, word = ("#1db954", "UP") if up else ("#e5484d", "DOWN")
            uptime = f"{100 * ups / checks:.0f}%" if checks else "-"
            rows += (f"<tr><td>{name}</td><td>{target}</td>"
                     f"<td style='color:{color}'>&#9679; {word}</td>"
                     f"<td>{f'{ms} ms' if up else '-'}</td><td>{uptime}</td></tr>")
        html = f"""<html><head><meta http-equiv="refresh" content="5">
        <title>Homelab status</title><style>
        body {{font-family:sans-serif;background:#0d1117;color:#e6edf3;max-width:1100px;margin:60px auto;padding:0 30px}}
        h1 {{font-size:48px}}
        table {{width:100%;font-size:28px;border-collapse:collapse}}
        td,th {{padding:16px 20px;border-bottom:1px solid #30363d;text-align:left}}
        p {{color:#8b949e;font-size:22px}}
        </style></head><body><h1>Homelab status</h1><table>
        <tr><th>Service</th><th>Address</th><th>Status</th><th>Response</th><th>Uptime</th></tr>
        {rows}</table><p>Updated {time.strftime('%H:%M:%S')}</p></body></html>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode())

    def log_message(self, *args):  # keep the terminal quiet
        pass

threading.Thread(target=loop, daemon=True).start()
print("Status page running on http://localhost:8080")
HTTPServer(("0.0.0.0", 8080), Page).serve_forever()
