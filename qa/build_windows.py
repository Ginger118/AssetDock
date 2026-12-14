"""Build private-data-free Windows packages, with reproducible payload selection."""
import urllib.request
from pathlib import Path
import hashlib
import os
import struct
import subprocess
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/"AssetDock"
BUILD=ROOT/"build"
SCRIPTS=ROOT/"qa/windows"
VERSION="0.5.0"
DIST=ROOT/"release"/VERSION
CSC=Path(os.environ.get("SystemRoot","C:/Windows"))/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"
FILES=["使用说明.md","app.py","bridge.py","connectors.py","library.py","sample.py",
       "index.html","app.js","style.css","logo.svg","knowledge.py","tree.js","tree.css","revisit.py","revisit.js","revisit.css"]

def sha(p):
    with p.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def dependencies():
    BUILD.mkdir(exist_ok=True)
    packages=[
        ("python-embed-3.12.10.zip","https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip",
         "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"),
        ("webview2-sdk.zip","https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.2903.40/microsoft.web.webview2.1.0.2903.40.nupkg",
         "ef128016dd1e51c59178c827ed5b8aa3322c57afa8675d930f8109505542ad74")]
    for name,url,expected in packages:
        path=BUILD/name
        if not path.exists():
            with urllib.request.urlopen(url,timeout=90) as resp:
                data=resp.read()
            if hashlib.sha256(data).hexdigest()!=expected:raise ValueError("Unexpected download: "+name)
            path.write_bytes(data)
        if sha(path)!=expected:raise ValueError("Unexpected dependency: "+name)


def python_files():
    with zipfile.ZipFile(BUILD/"python-embed-3.12.10.zip") as z:
        for name in z.namelist():
            if name=="python.cat":continue
            yield name,(b"python312.zip\r\n.\r\n..\r\n" if name=="python312._pth" else z.read(name))


def icon(path):
    frames=[]
    for n in [16,24,32,48,64,128]:
        pixels=bytearray()
        for row in reversed(range(n)):
            for col in range(n):
                x,y=(col+.5)*40/n,(row+.5)*40/n
                alpha=255 if max(0,abs(x-20)-8)**2+max(0,abs(y-20)-8)**2<121 else 0
                rgb=(49,89,237)
                w=abs(x-20)
                if w<=13 and 7+w/2<=y<=20-w/2:rgb=(255,255,255)
                if w<=13 and 23<=y+w/2<27:rgb=(212,229,255)
                if w<=13 and 30<=y+w/2<34:rgb=(146,184,255)
                pixels+=bytes((*reversed(rgb),alpha))
        pixels+=bytes(((n+31)//32)*4*n)
        frames.append((n,struct.pack("<IiiHHIIiiII",40,n,2*n,1,32,0,len(pixels),0,0,0,0)+pixels))
    header=struct.pack("<HHH",0,1,len(frames))
    offset=6+len(frames)*16
    for n,frame in frames:
        header+=struct.pack("<BBBBHHII",n,n,0,0,1,32,len(frame),offset)
        offset+=len(frame)
    path.write_bytes(header+b"".join(f for n,f in frames))

def build_exe(target,ico,archive=None):
    args=[str(CSC),"/nologo","/target:winexe","/optimize+","/platform:x64","/codepage:65001",
          "/win32icon:"+str(ico),"/out:"+str(target),"/r:System.Windows.Forms.dll",
          "/r:System.IO.Compression.dll","/r:System.IO.Compression.FileSystem.dll"]
    if archive:
        args+=["/define:PORTABLE","/resource:"+str(archive)+",payload.zip"]
    else:
        sdk=BUILD/"webview2-sdk.zip"
        if sha(sdk)!="ef128016dd1e51c59178c827ed5b8aa3322c57afa8675d930f8109505542ad74":
            raise ValueError("Unexpected WebView2 SDK")
        with zipfile.ZipFile(sdk) as z:
            for lib in ["Core","WinForms"]:
                name="Microsoft.Web.WebView2."+lib+".dll"
                dll=target.parent/name
                dll.write_bytes(z.read("lib/net462/"+name))
                args.append("/r:"+str(dll))
            (target.parent/"WebView2Loader.dll").write_bytes(z.read("build/native/x64/WebView2Loader.dll"))
            (target.parent/"WebView2-LICENSE.txt").write_bytes(z.read("LICENSE.txt"))
        args+=["/r:System.Drawing.dll","/r:System.Core.dll","/r:System.dll"]
    subprocess.run(args+[str(SCRIPTS/("Launcher.cs" if archive else "Desktop.cs"))],check=True,timeout=60)

def installer(payload,ico,output,smoke=False):
    compilers=[Path(os.environ.get("ISCC_EXE","ISCC.exe")),
       Path(os.environ.get("ProgramFiles(x86)","C:/Program Files (x86)"))/"Inno Setup 6/ISCC.exe",
       BUILD/"Inno6/ISCC.exe"]
    iscc=next((p for p in compilers if p.is_file()),None)
    if not iscc:raise RuntimeError("Specify ISCC_EXE for Inno Setup 6")
    args=[str(iscc),"/Qp","/DVersion="+VERSION,"/DPayload="+str(payload),"/DIconFile="+str(ico),
          "/O"+str(output)]
    if smoke:args+=["/DSmoke=1","/FSmokeSetup"]
    subprocess.run(args+[str(SCRIPTS/"AssetDock.iss")],check=True,timeout=240)

def build():
    dependencies()
    DIST.mkdir(parents=True,exist_ok=True)
    base=Path(tempfile.mkdtemp(prefix="win-",dir=BUILD))
    payload=base/"AssetDock"
    payload.mkdir()
    for name in FILES:
        data=(APP/name).read_bytes()
        if name.endswith(".cmd"):data=data.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
        (payload/name).write_bytes(data)
    runtime=payload/"runtime"
    runtime.mkdir()
    for name,data in python_files():
        (runtime/name).write_bytes(data)
    assert len(list(runtime.iterdir()))==34
    ico=base/"AssetDock.ico"
    icon(ico)
    build_exe(payload/"AssetDock.exe",ico)
    archive=DIST/f"AssetDock-{VERSION}-Windows-x64.zip"
    with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(payload.rglob("*")):
            if p.is_file():z.write(p,p.relative_to(base).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and len(z.namelist())==len(FILES)+39
        assert not any(n.endswith((".sqlite3",".jsonl",".db",".csv")) for n in z.namelist())
    build_exe(DIST/"AssetDock-Portable.exe",ico,archive)
    if archive.read_bytes() not in (DIST/"AssetDock-Portable.exe").read_bytes():
        raise ValueError("Portable executable contains a different archive")
    installer(payload,ico,DIST)
    (DIST/"SHA256SUMS.txt").write_text("".join(sha(p)+"  "+p.name+"\n" for p in [archive,DIST/"AssetDock-Portable.exe",DIST/"AssetDock-Setup.exe"]),encoding="utf-8")
    print("Verified payload:",base.name)
    print((DIST/"SHA256SUMS.txt").read_text())

if __name__=="__main__":
    build()
