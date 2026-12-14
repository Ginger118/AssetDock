"""Run the actual WinExe entry points in a disposable local profile, never the user's library."""
import json
import os
from pathlib import Path
import tempfile
import subprocess
import time
import zipfile
from urllib.request import Request, build_opener, ProxyHandler
from build_windows import BUILD,DIST,VERSION,installer,icon,sha
import ctypes
import psutil

tmp=Path(tempfile.mkdtemp(prefix="check-",dir=BUILD))
local=tmp/"本机 缓存"
data=local/"AssetDock"
source=tmp/"测试 文稿"
source.mkdir()
doc=source/"清单.md"
doc.write_text("初始版本",encoding="utf8")
home=tmp/"home"
home.mkdir()
env=dict(os.environ,HOME=str(home),USERPROFILE=str(home),LOCALAPPDATA=str(local),
         ASSETDOCK_TEST_READY="1",APPDATA=str(home/"roaming"))
opener=build_opener(ProxyHandler({}))

def close_test_window(job):
    children=psutil.Process(job.pid).children(recursive=True)
    group=[psutil.Process(job.pid)]+children
    allowed={p.pid for p in group if p.is_running() and p.name()=="AssetDock.exe" and Path(p.exe()).is_relative_to(tmp)}
    servers=[p for p in children if p.is_running() and p.name()=="python.exe" and Path(p.exe()).is_relative_to(tmp)]
    assert len(servers)==1
    windows=[]
    u=ctypes.windll.user32
    @ctypes.WINFUNCTYPE(ctypes.c_bool,ctypes.c_void_p,ctypes.c_void_p)
    def visit(w,param):
        pid=ctypes.c_ulong()
        u.GetWindowThreadProcessId(ctypes.c_void_p(w),ctypes.byref(pid))
        if pid.value in allowed:
            name=ctypes.create_unicode_buffer(400)
            u.GetWindowTextW(ctypes.c_void_p(w),name,400)
            if name.value.startswith("造物簿") and "AssetDock" in name.value:windows.append(w)
        return True
    u.EnumWindows(visit,0)
    assert len(windows)==1,windows
    assert u.PostMessageW(ctypes.c_void_p(windows[0]),0x0010,0,0)
    assert job.wait(15)==0
    assert not servers[0].is_running()

def check(exe,expected,initial=False):
    ready=data/"ready.txt"
    native=data/"native-ready.txt"
    error=data/"desktop-error.txt"
    if ready.exists():ready.unlink()
    if native.exists():native.unlink()
    job=subprocess.Popen([str(exe)],env=env,cwd=tmp,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(400):
            if error.exists():raise RuntimeError(error.read_text(encoding="utf-8"))
            if native.exists() and ready.is_file() and ready.stat().st_size: break
            if job.poll() is not None:raise RuntimeError("Start failure "+str(job.returncode))
            time.sleep(.1)
        assert native.exists(), "Native window did not load"
        url=ready.read_text()
        origin,key=url.split("/#")
        def post(op,**body):
            req=Request(origin+"/api",data=json.dumps(dict(op=op,**body)).encode(),
                    headers={"Origin":origin,"Content-Type":"application/json","X-AssetDock":key})
            with opener.open(req,timeout=10) as response:return json.load(response)
        assert "造物簿" in opener.open(origin,timeout=10).read().decode()
        state=post("state")
        assert Path(state["data"])==data and not state["sync"]["enabled"]
        if initial:
            assert state["demo"] and len(state["items"])==28 and len(state["revisit"]["cards"])==6
            post("roots",demo=True,roots=[dict(path=str(source),source="Codex",logs=False)])
        for _ in range(120):
            state=post("state")
            if not state["scanning"]:break
            time.sleep(.1)
        assert not state["demo"] and len(state["items"])==1
        a=state["items"][0]
        assert a["current"]==expected, a
        assert post("detail",demo=False,id=a["id"],num=1)["version"]["body"]=="初始版本"
        if initial:post("mark",demo=False,id=a["id"],star=True,note="人工保留")
        else:assert a["note"]=="人工保留" and a["star"]
        close_test_window(job)
        try:
            opener.open(origin,timeout=1)
        except OSError:
            pass
        else:
            raise AssertionError("HTTP service still alive after closing the app")
        print("PASS",exe.name,"start / local HTTP / persisted data / v"+str(expected),flush=True)
    finally:
        if job.poll() is None:job.terminate()

def main():
    print(tmp.name,flush=True)
    for line in (DIST/"SHA256SUMS.txt").read_text().splitlines():
        code,name=line.split("  ")
        assert sha(DIST/name)==code
    with zipfile.ZipFile(DIST/f"AssetDock-{VERSION}-Windows-x64.zip") as z:
        z.extractall(tmp)
    payload=tmp/"AssetDock"
    check(payload/"AssetDock.exe",1,True)
    doc.write_text("发布新版 · 复用测试",encoding="utf8")
    portable=DIST/"AssetDock-Portable.exe"
    check(portable,2)
    cache=list((data/"Portable").glob("*/app.py"))
    assert len(cache)==1 and cache[0].read_bytes()==(payload/"app.py").read_bytes()
    stamp=cache[0].stat().st_mtime_ns
    check(portable,2)
    assert stamp==cache[0].stat().st_mtime_ns and len(list((data/"Portable").iterdir()))==1
    print("PASS portable cache re-use",flush=True)
    ico=tmp/"icon.ico"
    icon(ico)
    installer(payload,ico,tmp,smoke=True)
    target=tmp/"中文 安装目录"/"AssetDock"
    flags=["/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART","/SP-"]
    actual=tmp/"unpacked"/"AssetDock"
    subprocess.run([DIST/"AssetDock-Setup.exe",*flags,"/PORTABLE=1","/DIR="+str(actual)],
                   env=env,check=True,timeout=90,cwd=tmp)
    def fingerprints(root):
        return {p.relative_to(root).as_posix():sha(p) for p in root.rglob("*") if p.is_file()}
    assert fingerprints(actual)==fingerprints(payload)
    print("PASS production setup extracted exactly the audited ZIP",flush=True)
    for step in (1,2):
        subprocess.run([tmp/"SmokeSetup.exe",*flags,"/DIR="+str(target),"/TASKS=desktopicon"],
                          env=env,check=True,timeout=90,cwd=tmp)
        assert (target/"SmokeShortcut.lnk").exists()
        for f in payload.rglob("*"):
            if f.is_file():assert sha(f)==sha(target/f.relative_to(payload))
        check(target/"AssetDock.exe",2)
        print("PASS install",step,"payload hashes and shortcut",flush=True)
    index=data/"library/index.sqlite3"
    old=sha(index)
    subprocess.run([target/"unins000.exe",*flags],cwd=tmp,env=env,check=True,timeout=90)
    assert not (target/"AssetDock.exe").exists()
    assert not (target/"SmokeShortcut.lnk").exists()
    assert index.is_file() and sha(index)==old
    print("PASS uninstall retained library",flush=True)

if __name__=="__main__":main()
