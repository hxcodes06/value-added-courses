"""Run this file in VS Code. The dashboard opens in the default browser."""
import argparse
import csv
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import webbrowser

from analytics import DATA, QuestionError
from harness import answer, model_available, ollama

WEB = Path(__file__).resolve().parent
FILES = {"/":WEB/"index.html","/app.js":WEB/"app.js","/style.css":WEB/"style.css",
         "/orders.csv":DATA/"orders.csv"}
LIMIT = 1_200_000


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, body, content_type="application/json"):
        if content_type == "application/json":
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type",content_type+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def local(self):
        names = (f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}")
        return self.headers.get("Host") in names and self.headers.get("Origin") in (None, *["http://"+n for n in names])

    def do_GET(self):
        if not self.local():
            return self.send(403, {"error":"Local access only"})
        if self.path == "/model":
            return self.send(200, {"ready":model_available()})
        if self.path not in FILES:
            return self.send(404, {"error":"Unknown path"})
        path = FILES[self.path]
        mime = {".html":"text/html",".css":"text/css",".js":"text/javascript",".csv":"text/csv"}[path.suffix]
        self.send(200, path.read_bytes(), mime)

    def do_POST(self):
        if not self.local() or self.path!="/ask" or self.headers.get_content_type()!="application/json":
            return self.send(403, {"error":"Use the local dashboard."})
        try:
            length = int(self.headers.get("Content-Length",0))
            if not 0 < length <= LIMIT:
                return self.send(413, {"error":"Choose a CSV smaller than 500 KB."})
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise ValueError()
            data = answer(body.get("question"), body.get("csv"), ollama if body.get("ai") is True else None)
            self.send(200,data)
        except QuestionError as err:
            self.send(422, {"error":str(err)})
        except (csv.Error, ValueError, TypeError, KeyError):
            self.send(400, {"error":"Check the question and CSV format, then try again."})


def start(port=0, launch=True):
    with ThreadingHTTPServer(("127.0.0.1",port),Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print("Canteen Copilot is running. Keep this window open.\n"+url+"\nPress Ctrl+C to stop.", flush=True)
        if launch:
            try:
                webbrowser.open(url)
            except (webbrowser.Error, OSError):
                print("Open the address above in your browser.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser",action="store_true")
    parser.add_argument("--port",type=int,default=0)
    args = parser.parse_args()
    start(args.port,not args.no_browser)
