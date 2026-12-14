"""Exercise the packaged local application with a disposable headless browser profile."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
import websocket

root = Path(__file__).resolve().parents[1]
build = root / "build"
app = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/"AssetDock"
tmp = Path(tempfile.mkdtemp(dir=build))
folder = tmp/"案例成品"
folder.mkdir()
doc = folder/"流程模板.md"
doc.write_text("初稿：归档已完成的选题", encoding="utf-8")
ks = tmp/"KnowledgeData"
(ks/"inbox").mkdir(parents=True)
(ks/"config.json").write_text(json.dumps(dict(product="personal-knowledge-sync",route="obsidian",start_day="2020-01-01")))
binary=next((Path.home()/"AppData/Local/ms-playwright").glob("chromium-*/chrome-win64/chrome.exe"))
service=subprocess.Popen([app/"runtime/python.exe","-B",app/"app.py","--data",tmp/"data","--no-browser"],stdout=subprocess.PIPE)
chrome=None
try:
    url=service.stdout.readline().decode().strip()
    assert url.startswith("http://127.0.0.1")
    chrome=subprocess.Popen([binary,"--headless","--remote-debugging-port=0","--user-data-dir="+str(tmp/"chrome"),"--no-first-run",
                           "--disable-gpu","--disable-background-networking","--disable-extensions","about:blank"],
                           stdout=subprocess.DEVNULL,stderr=(tmp/"chromelog").open("w"))
    for _ in range(70):
        if (tmp/"chrome/DevToolsActivePort").exists():break
        time.sleep(.1)
    port=(tmp/"chrome/DevToolsActivePort").read_text().splitlines()[0]
    target=json.load(urlopen("http://127.0.0.1:"+port+"/json/list"))[0]
    socket=websocket.create_connection(target["webSocketDebuggerUrl"],suppress_origin=True,timeout=12)
    events=[]
    def call(method,**params):
        socket.send(json.dumps(dict(id=1,method=method,params=params)))
        while True:
            ans=json.loads(socket.recv())
            if ans.get("id")==1:
                if "error" in ans:raise ValueError(ans["error"])
                return ans["result"]
            if ans.get("method")=="Runtime.exceptionThrown":
                events.append(ans["params"]["exceptionDetails"].get("text"))
    def js(expr):
        v=call("Runtime.evaluate",expression=expr,returnByValue=True,awaitPromise=True)
        if v.get("exceptionDetails"):raise ValueError(v["result"].get("description"))
        return v["result"].get("value")
    def wait(expr,n=70):
        for _ in range(n):
            if js(expr):return
            time.sleep(.1)
        print(js("document.body.innerText").encode('ascii','replace')[:1500])
        raise AssertionError(expr)
    def click(selector):
        query="document.querySelector("+json.dumps(selector)+")"
        wait("!!"+query)
        js(query+".click()")
        time.sleep(.13)
    def action(k):
        click('[data-act="'+k+'"]')
    def dimensions(width,height):
        call("Emulation.setDeviceMetricsOverride",width=width,height=height,deviceScaleFactor=1,mobile=False)
    def screenshot(name):
        time.sleep(.32)
        (build/(name+".png")).write_bytes(base64.b64decode(call("Page.captureScreenshot",format="png")["data"]))
    call("Runtime.enable")
    call("Page.enable")
    call("Page.addScriptToEvaluateOnNewDocument",source="window.chrome=window.chrome||{};window.chrome.webview={postMessage:()=>{}}")
    dimensions(1440,960)
    call("Page.navigate",url=url)
    wait("document.querySelectorAll('.kn.topic').length>=3")
    js("window.chrome=window.chrome||{};window.chrome.webview={postMessage:()=>{}};shell()")
    assert js("S.demo&&S.items.length===28&&document.querySelectorAll('.caption button').length===3")
    assert js("!document.body.innerText.includes('Users')&&document.body.innerText.includes('示例数据')")
    wait("!document.querySelector('#flowerPopup').hidden")
    assert js("S.revisit.cards.length===6 && S.revisit.prefs.count===3")
    screenshot("public-popup")
    js("window.testClip=''; Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async t=>{window.testClip=t}}})")
    click('#flowerPopup [data-act=flowerPick]')
    wait("modal.open && document.querySelector('#flowerPrompt').value.length>20")
    action("flowerWord")
    assert js("testClip===S.revisit.cards[0].words[0]")
    js("document.querySelector('#flowerPrompt').value='明天试录十分钟'")
    action("flowerCopy")
    assert js("testClip==='明天试录十分钟'")
    click('#modal [data-act=close]')
    js("desktopAction('reopen')")
    click('#flowerPopup [data-act=flowerToday]')
    wait("document.querySelectorAll('.flowerCard').length===3")
    assert js("!document.body.innerText.includes('Users')&&document.body.innerText.includes('示例数据')")
    dimensions(1440,1030)
    screenshot("public-flowers")
    dimensions(1440,960)
    action("flowerMore")
    assert js("document.querySelectorAll('.flowerCard').length===6")
    action("flowerLess")
    click('.flowerCard [data-act=flowerPick]')
    screenshot("public-continue")
    click('#modal [data-act=flowerView]')
    wait("panel.open && current.id===S.revisit.cards[0].id")
    click('#panel [data-act=close]')
    action("flowerWeek")
    wait("S.revisit.held.length===1 && S.revisit.cards.length===5")
    action("flowerDone")
    wait("S.revisit.held.length===2")
    action("flowerHistory")
    action("flowerRestore")
    wait("S.revisit.held.length===1")
    action("flowerRestore")
    wait("S.revisit.held.length===0")
    action("flowerSettings")
    js("document.querySelector('#flowerDays').value='90';document.querySelector('#flowerCount').value='1';document.querySelector('#flowerNotify').checked=false")
    action("flowerSave")
    wait("!modal.open&&S.revisit.cards.length===0&&!!document.querySelector('.flowerEmpty')")
    click('[data-act="nav"][data-arg="home"]')
    js("desktopAction('reopen')")
    assert js("document.querySelector('#flowerPopup').hidden")
    click('[data-act="nav"][data-arg="revisit"]')
    action("flowerSettings")
    js("document.querySelector('#flowerDays').value='14';document.querySelector('#flowerCount').value='5';document.querySelector('#flowerNotify').checked=true")
    action("flowerSave")
    wait("document.querySelectorAll('.flowerCard').length===5")
    js("document.querySelector('[data-act=flowerSettings]').click()")
    js("document.querySelector('#flowerDays').value='1';document.querySelector('#flowerCount').value='3'")
    action("flowerSave")
    wait("S.revisit.older.length>0")
    action("flowerOlder")
    click('.olderTalks .flowerCard [data-act=flowerPick]')
    wait("modal.open && document.querySelector('#flowerPrompt').value.includes('回顾当时的结论')")
    click('#modal [data-act=close]')
    dimensions(900,620)
    assert js("document.documentElement.scrollWidth<=900")
    click('[data-act="nav"][data-arg="home"]')
    dimensions(1440,960)
    wait("!document.querySelector('#toast').classList.contains('visible')")
    screenshot("public-map")
    click('.kn.area .kToggle')
    assert js("document.querySelector('.kn.area .kToggle').getAttribute('aria-expanded')==='false'")
    click('.kn.area .kToggle')
    click('[data-act="depth"][data-arg="6"]')
    assert js("document.querySelectorAll('.kn.leaf').length===28")
    click('[data-act="zoom"][data-arg="1"]')
    click('[data-act="mapFilter"][data-arg="代码"]')
    assert js("document.querySelectorAll('.kn.leaf').length===3")
    click('.kn.topic .nodeBody')
    action("placeGroup")
    js("document.querySelector('#assign-topic').value='示例新主题'")
    action("place")
    wait("S.items.some(a=>a.topic==='示例新主题')")
    click('[data-act="nav"][data-arg="talks"]')
    wait("document.querySelectorAll('.threadGroup').length===3")
    assert js("!document.body.innerText.includes('Users')&&document.body.innerText.includes('示例数据')")
    wait("!document.querySelector('#toast').classList.contains('visible')")
    screenshot("public-stories")
    click('.traceList summary')
    click('.steps summary')
    click('.evidence')
    wait("panel.open")
    click('#panel [data-act="close"]')
    click('[data-act="nav"][data-arg="devices"]')
    action("peerNew")
    assert js("(async()=>{let t=await api('manifest',{code:document.querySelector('#peerCode').value});return t.entries.length===4&&compareManifest(t,t).includes('相同版本 4 项')})()")
    click('[data-act="nav"][data-arg="overview"]')
    wait("document.querySelectorAll('.stat').length===4")
    action("review")
    wait("document.querySelector('#report').textContent.includes('各平台产出')")

    click('#modal [data-act="close"]')
    action("export")
    call("Browser.setDownloadBehavior",behavior="allow",downloadPath=str(tmp/"download"))
    click('[data-act="list"][data-arg="csv"]')
    for _ in range(40):
        if list((tmp/"download").glob("*.csv")):break
        time.sleep(.05)
    data=next((tmp/"download").glob("*.csv")).read_text(encoding="utf-8-sig")
    assert "标题" in data and len(data.splitlines())==52
    js("detail(S.items.find(a=>a.current>1).id)")
    wait("panel.open")
    click('[data-act="tab"][data-arg="diff"]')

    click('#panel [data-act="edit"]')
    js("document.querySelector('#note').value='检查说明'")
    action("saveNote")
    wait("current.note==='检查说明'")
    click('#panel [data-act="close"]')
    click('[data-act="nav"][data-arg="time"]')
    assert js("document.querySelectorAll('.event').length")>20

    click('[data-act="nav"][data-arg="home"]')
    dimensions(390,844)

    print("mobile width",js("document.documentElement.scrollWidth"))
    dimensions(1360,920)
    action("personal")
    action("addRoot")
    js("document.querySelector('#dir').value="+json.dumps(str(folder)))
    js("document.querySelector('#provider').value='创作助手'")
    action("addConfirm")
    action("saveRoots")
    wait("!S.demo&&!S.scanning&&S.items.length===1")
    assert js("S.items[0].source==='创作助手' && S.revisit.prefs.count===3 && !S.revisit.cards.length")
    js("desktopAction('reopen')")
    wait("!document.querySelector('#flowerPopup').hidden && document.querySelector('#flowerPopup').textContent.includes('暂时没有')")
    action("flowerHide")
    doc.write_text("新版：检查新版本的归档",encoding="utf-8")
    action("scan")
    wait("S.items[0].current===2")
    click('[data-act="nav"][data-arg="library"]')
    action("star")
    wait("S.items[0].star")
    click('[data-act="nav"][data-arg="sync"]')
    js("document.querySelector('#ksPath').value="+json.dumps(str(ks)))
    action("detect")
    js("window.confirm=()=>true")
    action("enable")
    wait("S.sync.enabled")
    click('[data-act="nav"][data-arg="library"]')
    click('.fileRow [data-act=detail]')
    action("preview")
    action("send")
    wait("S.sent===1")
    assert len(list((ks/"inbox").glob("*.md")))==1
    assert str(folder) not in next((ks/"inbox").glob("*.md")).read_text(encoding="utf-8")
    print("Browser PASS. Uncaught exceptions:",events)
    assert not events
    call("Browser.close")
finally:
    if chrome:
        try:chrome.wait(3)
        except subprocess.TimeoutExpired:chrome.terminate()
    service.terminate()
    service.wait()
