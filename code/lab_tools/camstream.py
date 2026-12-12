#!/usr/bin/env python3
"""MJPEG live view + snapshot for the lab BRIO. http://<pi>:8090/"""
import subprocess, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

latest = b""
cond = threading.Condition()


def capture():
    global latest
    while True:
        p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-f", "v4l2", "-input_format", "mjpeg",
                              "-video_size", "1920x1080", "-framerate", "15", "-i", "/dev/video0",
                              "-c:v", "copy", "-f", "mjpeg", "-"], stdout=subprocess.PIPE)
        buf = b""
        while True:
            chunk = p.stdout.read(65536)
            if not chunk:
                break
            buf += chunk
            while True:
                s = buf.find(b"\xff\xd8")
                e = buf.find(b"\xff\xd9", s + 2)
                if s < 0 or e < 0:
                    break
                frame = buf[s:e + 2]
                buf = buf[e + 2:]
                with cond:
                    latest = frame
                    cond.notify_all()
        p.wait()
        time.sleep(1)


PAGE = b"""<!doctype html><meta name=viewport content="width=device-width">
<title>Lab camera</title><body style="margin:0;background:#111">
<div style="position:relative">
<img id=v style="width:100%;height:auto;display:block">
<div style="position:absolute;top:50%;left:0;right:0;border-top:1px dashed #0f0"></div>
<div style="position:absolute;left:50%;top:0;bottom:0;border-left:1px dashed #0f0"></div></div>
<div id=fps style="position:fixed;top:4px;left:6px;color:#0f0;font:12px monospace"></div>
<script>
// Self-paced pull: request the next frame only after the previous one loaded,
// so a slow link lowers the frame rate instead of piling up latency.
const v = document.getElementById('v'), fps = document.getElementById('fps');
let n = 0, t0 = performance.now();
function next() { v.src = '/snapshot.jpg?t=' + Date.now(); }
v.onload = () => { n++; const dt = (performance.now() - t0) / 1000;
  if (dt > 2) { fps.textContent = (n / dt).toFixed(1) + ' fps'; n = 0; t0 = performance.now(); } next(); };
v.onerror = () => setTimeout(next, 500);
next();
</script></body>"""


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(PAGE)
        elif self.path.startswith("/snapshot"):
            with cond:
                cond.wait(2)
                f = latest
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(f)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(f)
        elif self.path == "/stream":
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f")
            self.end_headers()
            try:
                while True:
                    with cond:
                        cond.wait(2)
                        f = latest
                    self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(f) + f + b"\r\n")
            except (BrokenPipeError, ConnectionResetError):
                pass
        else:
            self.send_error(404)


threading.Thread(target=capture, daemon=True).start()
ThreadingHTTPServer(("0.0.0.0", 8090), H).serve_forever()
