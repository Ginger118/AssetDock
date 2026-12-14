"""One-way handoff through KnowledgeSync's supported inbox. No imports of its private code."""
import json
import os
import tempfile
from pathlib import Path

from connectors import digest, iso, linked
from library import markdown

ROUTES = {"obsidian": "Obsidian", "feishu": "飞书", "parallel": "飞书 + Obsidian", "relay": "飞书 → Obsidian"}
NATIVE = {"Codex", "ChatGPT", "Gemini"}


def detect():
    local = Path(os.environ.get("LOCALAPPDATA", Path.home()/"AppData/Local"))/"KnowledgeSync"
    if os.name != "nt":
        local = Path.home()/"Library/Application Support/KnowledgeSync"
    pointer = local/"data-path.txt"
    try:
        return pointer.read_text(encoding="utf-8").strip() if pointer.is_file() else str(local/"Data")
    except OSError:
        return str(local/"Data")


def inspect(path):
    root = Path(path)
    if not root.is_absolute() or str(root).startswith(("\\\\", "//")):
        raise ValueError("请选择本机 KnowledgeSync 数据目录")
    try:
        cfg = json.loads((root/"config.json").read_text(encoding="utf-8-sig"))
    except (ValueError, OSError):
        raise ValueError("没有读到 KnowledgeSync 配置，请选包含 config.json 的数据目录") from None
    if not isinstance(cfg, dict) or cfg.get("product") != "personal-knowledge-sync" or not (root/"inbox").is_dir() or linked(root/"inbox"):
        raise ValueError("未找到有效的 KnowledgeSync 收件箱")
    route = cfg.get("route", "parallel")
    if route not in ROUTES:
        raise ValueError("暂不支持该同步路线")
    # A destination change requires the user to confirm again before automatic handoff.
    scope = digest(json.dumps([str(root.resolve()), route, cfg.get("vault"), cfg.get("feishu"),
                               cfg.get("exchange")], sort_keys=True))
    return dict(path=str(root.resolve()), route=ROUTES[route], scope=scope, paused=bool(cfg.get("paused")),
                cloud=route != "obsidian", exchange=bool(cfg.get("exchange")), since=cfg.get("start_day", ""))


def configure(lib, opts):
    if not opts.get("enabled"):
        with lib.db:
            lib.put("sync", {"enabled": False, "path": lib.get("sync", {}).get("path", detect())})
        return
    dest = inspect(opts["path"])
    if opts.get("scope") != dest["scope"]:
        raise ValueError("目标已变化，请重新检测后确认")
    for item in lib.get("roots", []):
        if Path(dest["path"]).is_relative_to(Path(item["path"])) or Path(item["path"]).is_relative_to(dest["path"]):
            raise ValueError("请将采集目录与同步数据目录分开")
    with lib.db:
        lib.put("sync", dict(enabled=True, path=dest["path"], scope=dest["scope"], route=dest["route"],
                            auto=bool(opts.get("auto")), content=bool(opts.get("content"))))


def payload(lib, aid, num):
    cfg = lib.get("sync", {})
    if not cfg.get("enabled"):
        raise ValueError("请先启用 KnowledgeSync 联动")
    dest = inspect(cfg["path"])
    if dest["scope"] != cfg["scope"]:
        raise ValueError("同步目标有变化，已暂停投递。请重新确认路线")
    a = lib.detail(aid, num, enrich=False)
    v = a["version"]
    text = markdown(a, private=False, include=cfg["content"])
    if len(text) > 32000:
        text = text[:32000] + "\n（仅发送前 32,000 字，原件保留在本机）"
    key = digest(json.dumps([aid, v["num"], v["checksum"], text, dest["scope"]], ensure_ascii=False))
    return dict(text=text, key=key, title=a["title"], num=v["num"], source=v["source"],
                native=v["source"] in NATIVE, dest=dest)


def send(lib, aid, num, expected):
    p = payload(lib, aid, num)
    if p["key"] != expected:
        raise ValueError("内容已变更，请重新预览")
    if lib.db.execute("SELECT 1 FROM outbox WHERE id=?", (p["key"],)).fetchone():
        return "该内容已交给 KnowledgeSync，未重复写入"
    box = Path(p["dest"]["path"])/"inbox"
    now = iso()
    if p["dest"]["since"] > now[:10]:
        raise ValueError("KnowledgeSync 采集起始日期晚于今天，请先检查设置")
    # v2.5.1 permits only three source values in JSON. Other sources use the documented text inbox.
    name = "assetdock-"+p["key"]+(".kbsync.json" if p["native"] else ".md")
    text = p["text"]
    if p["native"]:
        text = json.dumps(dict(schema=1, source=p["source"], conversation_id="assetdock-"+aid,
                               title="造物簿 · "+p["title"], messages=[dict(id=p["key"], role="assistant",
                               text=text, at=now)]), ensure_ascii=False)
    path = box/name
    if not path.exists():
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=box, delete=False) as f:
                tmp = f.name
                f.write(text.encode("utf-8"))
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
        finally:
            if tmp and os.path.exists(tmp):
                os.unlink(tmp)
    elif linked(path) or (not p["native"] and path.read_text(encoding="utf-8") != text):
        raise ValueError("收件箱同名文件已变动，请检查")
    with lib.db:
        lib.db.execute("INSERT OR IGNORE INTO outbox VALUES(?,?,?,?,?,?)",
                       (p["key"], aid, p["num"], now, p["dest"]["route"], name))
    return "已写入收件箱，等待 KnowledgeSync 同步"


def auto(lib):
    cfg = lib.get("sync", {})
    if not cfg.get("enabled") or not cfg.get("auto"):
        return
    for row in lib.db.execute("SELECT id,current FROM assets WHERE star=1 AND missing=0").fetchall():
        p = payload(lib, row["id"], row["current"])
        send(lib, row["id"], row["current"], p["key"])
