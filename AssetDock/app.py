import argparse
import ctypes
import json
import os
import secrets
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import bridge
import knowledge
import revisit
from connectors import SOURCES, linked
from library import Library, markdown
from sample import seed

HERE = Path(__file__).resolve().parent
HOME = Path.home()
DEFAULT = (Path(os.environ.get("LOCALAPPDATA", HOME/"AppData/Local"))/"AssetDock"
           if os.name == "nt" else HOME/".local/share/AssetDock")


def browse():
    if sys.platform == "darwin":
        result = subprocess.run(["/usr/bin/osascript", "-e",
            'POSIX path of (choose folder with prompt "选择造物簿采集目录")'],
            capture_output=True, text=True, encoding="utf-8")
        if result.returncode and "-128" not in result.stderr:
            raise ValueError("无法打开目录选择器，请粘贴完整路径")
        return result.stdout.strip().rstrip("/")
    if os.name != "nt":
        raise ValueError("请粘贴目录的绝对路径")
    from ctypes import wintypes as w
    class Info(ctypes.Structure):
        _fields_ = [("hwnd", w.HWND), ("root", ctypes.c_void_p), ("display", w.LPWSTR),
                    ("title", w.LPCWSTR), ("flags", w.UINT), ("callback", ctypes.c_void_p),
                    ("param", w.LPARAM), ("image", ctypes.c_int)]
    shell, ole = ctypes.windll.shell32, ctypes.windll.ole32
    ole.CoInitialize(None)
    try:
        buf = ctypes.create_unicode_buffer(32768)
        info = Info(None, None, buf, "选择本机目录", 0x51, None, 0, 0)
        shell.SHBrowseForFolderW.restype = ctypes.c_void_p
        item = shell.SHBrowseForFolderW(ctypes.byref(info))
        if not item:
            return ""
        try:
            return buf.value if shell.SHGetPathFromIDListW(ctypes.c_void_p(item), buf) else ""
        finally:
            ole.CoTaskMemFree(ctypes.c_void_p(item))
    finally:
        ole.CoUninitialize()


def pending_path(path, source, logs):
    return source=="WorkBuddy" and path==(HOME/(".workbuddy/projects" if logs else "WorkBuddy"))


def suggestions():
    guesses = [("Codex", ".codex/sessions"), ("Codex", ".codex/archived_sessions"),
               ("WorkBuddy", ".workbuddy/projects"), ("Claude Code", ".claude/projects"),
               ("CodeBuddy", ".codebuddy/projects"), ("WorkBuddy", "WorkBuddy")]
    return [dict(path=str(HOME/p), source=s, logs=p!="WorkBuddy", available=(HOME/p).is_dir())
            for s,p in guesses if p != ".codex/archived_sessions" or (HOME/p).is_dir()]


class Desk:
    def __init__(self, data):
        self.data = data.resolve()
        self.real, self.demo = Library(data/"library"), Library(data/"sample")
        seed(self.demo)
        self.show_demo = not self.real.get("configured", False)
        self.lock = threading.Lock()
        self.touched = time.monotonic()
        self.sync_error = ""
        self.scan_error = ""
        self.scanning = False
        self.paused = self.real.get("paused",False)
        self.cancel = threading.Event()
        self.closing = threading.Event()
        self.last = 0
        self.change = 0

    @property
    def lib(self):
        return self.demo if self.show_demo else self.real

    def state(self):
        sync = self.real.get("sync", {"enabled":False, "path":bridge.detect()})
        items = knowledge.annotate(self.lib,self.lib.items())
        sources = list(dict.fromkeys(SOURCES+[a["source"] for a in items]+
                    [v["source"] for a in items for v in a["versions"]]))
        waiting=[r["path"] for r in self.real.get("roots",[]) if r.get("wait") and not Path(r["path"]).is_dir()]
        return dict(demo=self.show_demo, configured=self.real.get("configured", False),paused=self.paused,
                    picks=self.lib.get("picks",[]), waiting=waiting,
                    items=items, revisit=revisit.daily(self.lib,items), last=self.real.get("last"), sources=sources,
                    roots=self.real.get("roots", []), suggestions=suggestions(), sync=sync, data=str(self.data),
                    syncError=self.sync_error, scanError=self.scan_error, scanning=self.scanning,
                    change=self.change, sent=self.real.db.execute("SELECT COUNT(*) FROM outbox").fetchone()[0])

    def validate(self, roots):
        if not isinstance(roots, list) or len(roots) > 50:
            raise ValueError("请最多选择 50 个目录")
        cleaned = []
        ks = Path(self.real.get("sync", {}).get("path", bridge.detect())).resolve()
        for r in roots:
            path = Path(str(r["path"]).strip().strip('"')).expanduser()
            if not path.is_absolute() or str(path).startswith(("\\\\", "//")) or linked(path):
                raise ValueError("请使用本机目录的完整路径，不支持快捷方式或网络地址")
            path = path.resolve()
            optional = pending_path(path,r["source"],r["logs"])
            if (not path.is_dir() and not optional) or path.parent == path or path == HOME:
                raise ValueError(f"请指定可访问的项目或会话子目录 · {path}")
            if path == HERE or path.is_relative_to(self.data) or path.is_relative_to(ks) or ks.is_relative_to(path):
                raise ValueError("请避开软件自身、索引和 KnowledgeSync 数据目录")
            label = r["source"].strip()
            if not 1 <= len(label) <= 32 or not label.isprintable() or type(r["logs"]) is not bool:
                raise ValueError("请输入 1 至 32 字的平台名称")
            for other in cleaned:
                q = Path(other["path"])
                if r["logs"] == other["logs"] and (path.is_relative_to(q) or q.is_relative_to(path)):
                    raise ValueError("同类目录重叠，请保留其中一个")
            item = dict(path=str(path), source=label, logs=r["logs"])
            if optional:
                item["wait"] = True
            cleaned.append(item)
        return cleaned

    def automatic(self):
        if self.paused or self.closing.is_set():
            return
        try:
            bridge.auto(self.real)
            self.sync_error = ""
        except (ValueError, OSError) as ex:
            self.sync_error = str(ex)

    def start_scan(self):
        if self.scanning or self.paused or self.closing.is_set():
            return
        self.cancel.clear()
        self.scanning = True
        self.scan_error = ""
        excluded = [self.data, HERE, self.real.get("sync", {}).get("path", bridge.detect())]
        def work():
            other = None
            try:
                other = Library(self.real.root)
                other.scan(excluded,self.cancel)
                with self.lock:
                    self.automatic()
            except Exception as ex:
                self.scan_error = str(ex)
            finally:
                if other:
                    other.close()
                with self.lock:
                    self.scanning = False
                    self.change += 1
                    self.last = time.monotonic()
        threading.Thread(target=work, daemon=True).start()

    def request(self, req):
        op = req["op"]
        self.touched = time.monotonic()
        if op == "browse":
            return browse()
        with self.lock:
            if op == "ping":
                return dict(change=self.change, scanning=self.scanning, demo=self.show_demo, date=revisit.day().isoformat())
            if op == "state":
                return self.state()
            if req.get("demo") != self.show_demo:
                raise ValueError("资料库已切换，请刷新页面")
            if op=="revisit":
                revisit.change(self.lib,knowledge.annotate(self.lib,self.lib.items()),req)
                self.change+=1
                return self.state()
            if op=="manifest":
                return knowledge.manifest(self.lib, req["code"])
            if op=="move":
                knowledge.move(self.lib,req["ids"],req["area"],req["topic"])
                self.change+=1
                return self.state()
            if op == "toggle" and not self.show_demo:
                self.paused=not self.paused
                if self.paused:
                    self.cancel.set()
                with self.real.db:
                    self.real.put("paused",self.paused)
                if not self.paused:
                    self.start_scan()
                self.change += 1
                return self.state()
            if op == "mode":
                self.show_demo = bool(req["sample"])
            elif op == "roots":
                if self.scanning:
                    raise ValueError("正在采集，稍后再保存")
                roots = self.validate(req["roots"])
                with self.real.db:
                    self.real.put("configured", True)
                    self.real.put("roots", roots)
                self.show_demo = False
                self.start_scan()
            elif op == "scan" and not self.show_demo:
                self.start_scan()
            elif op == "inspect":
                return bridge.inspect(req["path"])
            elif op == "sync" and not self.show_demo:
                bridge.configure(self.real, req["opts"])
                self.automatic()
            elif op in ("detail", "mark", "preview", "send", "reveal"):
                aid, num = req["id"], req.get("num")
                if op == "detail":
                    a = self.lib.detail(aid, num)
                    return dict(a, markdown=markdown(a))
                if op == "mark":
                    self.lib.mark(aid, req["star"], req["note"])
                    if not self.show_demo:
                        self.automatic()
                elif op == "reveal":
                    p = Path(self.lib.detail(aid, num)["path"])
                    if not p.is_file() or linked(p):
                        raise ValueError("原件已移动或不再可用，可复制路径或导出索引")
                    if os.name == "nt":
                        subprocess.Popen([str(Path(os.environ["SystemRoot"])/"explorer.exe"), "/select,", str(p)])
                    elif sys.platform == "darwin":
                        subprocess.Popen(["open", "-R", str(p)])
                    else:
                        subprocess.Popen(["xdg-open", str(p.parent)])
                    return True
                elif self.show_demo:
                    raise ValueError("示例库不能同步")
                elif op == "preview":
                    return bridge.payload(self.real, aid, num)
                elif op == "send":
                    result = bridge.send(self.real, aid, num, req["key"])
                    self.change += 1
                    return result
            else:
                raise ValueError("操作不可用")
            self.change += 1
            return self.state()


STATIC = {"/revisit.js": ("revisit.js","text/javascript"), "/revisit.css": ("revisit.css","text/css"),
          "/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/tree.js": ("tree.js","text/javascript"), "/tree.css": ("tree.css","text/css"),
          "/style.css": ("style.css", "text/css"), "/logo.svg": ("logo.svg", "image/svg+xml")}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, status=200, mime="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=True).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime+"; charset=UTF-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != self.server.addr or self.path not in STATIC:
            return self.reply({}, 404)
        name, mime = STATIC[self.path]
        self.reply((HERE/name).read_bytes(), mime=mime)

    def do_POST(self):
        if (self.path != "/api" or self.headers.get("Host") != self.server.addr
                or self.headers.get("Origin") != "http://"+self.server.addr
                or not secrets.compare_digest(self.headers.get("X-AssetDock", ""), self.server.token)):
            return self.reply({"error":"窗口已过期，请重新启动造物簿"}, 403)
        try:
            n = int(self.headers["Content-Length"])
            if n < 0 or n > 100000:
                raise ValueError("请求过大")
            request = json.loads(self.rfile.read(n))
            if self.server.test_mode and request.get("op")=="end-test":
                self.server.testing_done = True
                return self.reply(True)
            result = self.server.desk.request(request)
        except (OSError, ValueError, KeyError, TypeError) as ex:
            return self.reply({"error":str(ex)}, 400)
        except Exception as ex:
            return self.reply({"error":"本机操作失败 · "+str(ex)}, 500)
        self.reply(result)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=DEFAULT)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--desktop",action="store_true")
    args = parser.parse_args()
    if not args.desktop and not args.no_browser:
        if os.name=="nt" and (HERE/"AssetDock.exe").is_file():
            subprocess.Popen([str(HERE/"AssetDock.exe")])
            return
        raise RuntimeError("请从造物簿的桌面应用启动")
    desk = Desk(args.data)
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as http:
        http.addr = "127.0.0.1:"+str(http.server_port)
        http.desk, http.token = desk, secrets.token_urlsafe(32)
        url = "http://"+http.addr+"/#"+http.token
        http.test_mode = args.no_browser and os.environ.get("ASSETDOCK_TEST_READY")=="1"
        http.testing_done = False
        if http.test_mode:
            (args.data/"ready.txt").write_text(url, encoding="utf-8")
        if sys.stdout:
            print(url, flush=True)
        if args.desktop:
            def watch_parent():
                try:
                    sys.stdin.readline()
                finally:
                    desk.closing.set()
                    desk.cancel.set()
            threading.Thread(target=watch_parent,daemon=True).start()
        http.timeout = .4
        while desk.scanning or (not http.testing_done and not desk.closing.is_set() and
                                 (args.desktop or time.monotonic()-desk.touched < 180)):
            with desk.lock:
                if not desk.scanning and not desk.show_demo and time.monotonic()-desk.last > 60 and desk.real.get("roots"):
                    desk.start_scan()
            http.handle_request()
    desk.real.close()
    desk.demo.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        if sys.stderr is not None or os.name != "nt":
            raise
        ctypes.windll.user32.MessageBoxW(None, str(exc), "造物簿启动失败", 16)
