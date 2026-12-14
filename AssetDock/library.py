"""SQLite index and version history. No source files are modified."""
import difflib
import json
import os
import re
import sqlite3
from pathlib import Path

from connectors import digest, file_item, files, iso, linked, normal, offline, stamp, transcript

RULES = [
    (r"提示词|prompt\b", "提示词", "可作为下一次生成的起点，保留输入条件和输出格式。"),
    (r"模板|清单|SOP\b|指南|手册|教程|规范|流程|检查表|操作步骤|template|README", "可复用", "可用于重复任务或交接，省去重新整理步骤的时间。"),
    (r"决策|选型|取舍|对比|架构|路线图|方案|需求|复盘", "决策依据", "保留了选择方案时的依据，后续评审时可以回查。"),
    (r"脚本|自动化|批量|自动生成|自动同步|自动归档|自动提取|批处理", "自动化", "可在下一批数据上复用，减少重复操作。"),
    (r"发布|定稿|交付|最终版|release|final\b|上线", "可交付", "有明确的交付标记，适合回查发布内容。"),
    (r"报告|看板|指标|统计|周报|调研|分析", "参考数据", "可作为后续分析的比较基准。"),
]
FALLBACK = {
    "代码": ("实现参考", "保留具体实现，可在相似功能中查阅或复用。"),
    "表格": ("参考数据", "保留结构化数据，便于下次统计时比对。"),
    "设计": ("视觉素材", "保留设计原件，后续制作同系列内容时可取用。"),
    "演示": ("展示材料", "可用于复述思路和准备下一次分享。"),
    "影音": ("媒体素材", "可用于下一次剪辑或二次创作。"),
    "工具包": ("交付物", "保留了交付文件的路径和内容指纹，便于核对版本。"),
}


def value(title, kind, body, version):
    for pattern, label, reason in RULES:
        match = re.search(pattern, title+"\n"+(body or "")[:800], re.I)
        if match:
            return label, f"识别到「{match[0]}」。{reason}"
    if version > 1:
        return "持续迭代", f"已记录 {version} 版，便于对照变更和回查早期方案。"
    return FALLBACK.get(kind, ("待评估", "暂时没有足够线索。可写下这份产出解决了什么问题。"))


def version_family(path):
    """Explicit suffixes only. Keep sibling paths as separate assets, even with similar names."""
    path = Path(path)
    match = re.search(r"(?i)(?:[ ._-]+(?:v|ver|version)[ ._-]*(\d+(?:\.\d+)*)|[ ._-]*第(\d+)版)$", path.stem)
    if not match or not path.stem[:match.start()].strip():
        return None
    numbers = match[1] or match[2]
    return (normal(path.parent), path.stem[:match.start()].casefold(), path.suffix.lower()), tuple(map(int, numbers.split(".")))


SCHEMA = """
CREATE TABLE IF NOT EXISTS assets(
 id TEXT PRIMARY KEY, title TEXT, kind TEXT, project TEXT, source TEXT, path TEXT,
 thread TEXT, star INTEGER DEFAULT 0, note TEXT DEFAULT '', label TEXT, reason TEXT,
 current INTEGER, missing INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS versions(
 asset TEXT, num INTEGER, at TEXT, clock TEXT, saved TEXT, checksum TEXT, size INTEGER,
 body TEXT, line INTEGER, source TEXT, PRIMARY KEY(asset,num));
CREATE TABLE IF NOT EXISTS inputs(origin TEXT, path TEXT, stamp TEXT, PRIMARY KEY(origin,path));
CREATE TABLE IF NOT EXISTS conversation_activity(
 origin TEXT, path TEXT, conversation TEXT, at TEXT, PRIMARY KEY(origin,path,conversation));
CREATE TABLE IF NOT EXISTS links(reply TEXT, file TEXT, PRIMARY KEY(reply,file));
CREATE TABLE IF NOT EXISTS observations(id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS outbox(id TEXT PRIMARY KEY, asset TEXT, num INTEGER, at TEXT, target TEXT, name TEXT);
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
CREATE INDEX IF NOT EXISTS by_file ON links(file);
"""


class Library:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.root/"index.sqlite3", timeout=15, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def get(self, key, default=None):
        row = self.db.execute("SELECT v FROM settings WHERE k=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def put(self, key, data):
        self.db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (key, json.dumps(data, ensure_ascii=False)))

    def record(self, r):
        db = self.db
        aid = digest(r["key"])[:32]
        if r["line"]:
            fingerprint = digest(f'{aid}:{r["line"]}:{r["checksum"]}')
            if not db.execute("INSERT OR IGNORE INTO observations VALUES(?)", (fingerprint,)).rowcount:
                db.execute("UPDATE assets SET missing=0,path=? WHERE id=?", (r["path"], aid))
                return 0
        old = db.execute("""SELECT v.num,v.checksum FROM versions v WHERE asset=? ORDER BY num DESC LIMIT 1""",
                         (aid,)).fetchone()
        if old and old["checksum"] == r["checksum"]:
            db.execute("UPDATE assets SET missing=0,path=? WHERE id=?", (r["path"], aid))
            return 0
        num = (old["num"] if old else 0) + 1
        label, reason = value(r["title"], r["kind"], r["body"], num)
        db.execute("""INSERT INTO assets(id,title,kind,project,source,path,thread,label,reason,current)
                    VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
                    title=excluded.title,kind=excluded.kind,project=excluded.project,source=excluded.source,
                    path=excluded.path,thread=excluded.thread,label=excluded.label,reason=excluded.reason,
                    current=excluded.current,missing=0""", (aid, r["title"], r["kind"], r["project"], r["source"],
                    r["path"], r["thread"], label, reason, num))
        db.execute("INSERT INTO versions VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (aid, num, r["at"], r["clock"], iso(), r["checksum"], r["size"], r["body"], r["line"], r["source"]))
        if r["line"]:
            db.execute("DELETE FROM links WHERE reply=?", (aid,))
            db.executemany("INSERT OR IGNORE INTO links VALUES(?,?)", [(aid, f) for f in r.get("refs", [])])
        return 1

    def scan(self, excluded=(), cancel=None):
        errors, count, opened, skipped = [], 0, 0, 0
        omit = {normal(p) for p in excluded}
        for conf in self.get("roots", []):
            if cancel and cancel.is_set():
                break
            root, source, logs = Path(conf["path"]), conf["source"], conf["logs"]
            if conf.get("wait") and not root.exists():
                continue
            if not root.is_dir() or linked(root):
                errors.append(f"目录不可用 · {root}")
                continue
            origin = digest(json.dumps(conf, sort_keys=True))
            seen = set()
            with self.db:
                cache = dict(self.db.execute("SELECT path,stamp FROM inputs WHERE origin=?", (origin,)))
                for path in files(root, logs, omit, errors):
                    if cancel and cancel.is_set():
                        break
                    name = str(path)
                    seen.add(name)
                    try:
                        info = path.stat()
                        version_stamp=("turns1:" if logs else "")+stamp(info)
                        if cache.get(name) == version_stamp:
                            continue
                        if offline(info):
                            skipped += 1
                            continue
                        before = len(errors)
                        activity={}
                        items = transcript(path, info, source, errors, activity) if logs else [
                            file_item(path, info, source, root.name)]
                        if cancel and cancel.is_set():
                            break
                        for row in items:
                            count += self.record(row)
                        opened += 1
                        if len(errors) == before:
                            if logs:
                                self.db.execute("DELETE FROM conversation_activity WHERE origin=? AND path=?",(origin,name))
                                self.db.executemany("INSERT INTO conversation_activity VALUES(?,?,?,?)",
                                                    [(origin,name,key,at) for key,at in activity.items()])
                            self.db.execute("INSERT OR REPLACE INTO inputs VALUES(?,?,?)", (origin, name, version_stamp))
                    except (ValueError, OSError, OverflowError, UnicodeError) as exc:
                        errors.append(f"{path.name} · {type(exc).__name__}")
                if cancel and cancel.is_set():
                    break
                for path in cache.keys() - seen:
                    if not os.path.isfile(path):
                        self.db.execute("UPDATE assets SET missing=1 WHERE path=?", (path,))
                        self.db.execute("DELETE FROM inputs WHERE origin=? AND path=?", (origin, path))
                        self.db.execute("DELETE FROM conversation_activity WHERE origin=? AND path=?", (origin,path))
        result = dict(at=iso(), count=count, opened=opened, skipped=skipped, errors=errors[:12], failed=len(errors))
        with self.db:
            self.put("last", result)
        return result

    def items(self):
        rows = [dict(r, versions=[]) for r in self.db.execute("SELECT * FROM assets")]
        by_id = {r["id"]: r for r in rows}
        for v in self.db.execute("SELECT asset,num,at,source FROM versions ORDER BY num DESC"):
            by_id[v["asset"]]["versions"].append(dict(num=v["num"], at=v["at"], source=v["source"]))
        for r in rows:
            r["at"] = r["versions"][0]["at"]
        return sorted(rows, key=lambda a: a["at"], reverse=True)

    def detail(self, aid, num=None, *, enrich=True):
        a = self.db.execute("SELECT * FROM assets WHERE id=?", (aid,)).fetchone()
        if not a:
            raise ValueError("没有找到该资产")
        num = int(num or a["current"])
        v = self.db.execute("SELECT * FROM versions WHERE asset=? AND num=?", (aid, num)).fetchone()
        if not v:
            raise ValueError("没有找到该版本")
        prev = self.db.execute("SELECT body FROM versions WHERE asset=? AND num=?", (aid, num-1)).fetchone()
        diff = None
        if enrich and prev and prev[0] is not None and v["body"] is not None:
            if len(prev[0])+len(v["body"]) < 120000:
                diff = "\n".join(difflib.unified_diff(prev[0].splitlines(), v["body"].splitlines(),
                                 f"v{num-1}", f"v{num}", lineterm="", n=2)) or "文本行一致，可能仅编码或换行符发生变化。"
            else:
                diff = "文本较长，请分别导出两个版本后比较。"
        rel = self.db.execute("""SELECT id,title,source FROM assets WHERE id IN
                (SELECT file FROM links WHERE reply=? UNION SELECT reply FROM links WHERE file=?)""", (aid, aid))
        siblings = []
        family = enrich and not a["thread"] and version_family(a["path"])
        if family:
            for r in self.db.execute("SELECT id,title,path FROM assets WHERE thread='' AND project=? AND id<>?", (a["project"],aid)):
                other = version_family(r["path"])
                if other and family[0]==other[0]:
                    siblings.append(dict(id=r["id"], title=r["title"], order=other[1]))
            siblings.sort(key=lambda r:r["order"], reverse=True)
        sent = self.db.execute("SELECT at,target FROM outbox WHERE asset=? AND num=? ORDER BY at DESC LIMIT 1", (aid,num)).fetchone()
        return dict(a, version=dict(v), related=[dict(row) for row in rel], siblings=siblings, diff=diff,
                    sent=dict(sent) if sent else None, exists=Path(a["path"]).is_file())

    def mark(self, aid, star, note):
        if type(star) is not bool or not isinstance(note, str) or len(note) > 500:
            raise ValueError("价值说明限 500 字")
        with self.db:
            if not self.db.execute("UPDATE assets SET star=?,note=? WHERE id=?", (star, note.strip(), aid)).rowcount:
                raise ValueError("没有找到该资产")


def markdown(item, private=True, include=True):
    v = item["version"]
    # The public card omits local paths, conversation IDs and file fingerprints.
    lines = [f'【造物簿】{item["title"]} · v{v["num"]}', "",
             f'来源 · {v["source"]}   |   {item["kind"]}   |   {item["project"]}',
             f'{v["clock"]} · {v["at"]}', "", "## 价值", item["note"] or item["reason"]]
    if private:
        lines += ["", "## 溯源", item["path"]]
        if v["line"]:
            lines.append(f'会话 {item["thread"]} · 第 {v["line"]} 行')
        lines.append("SHA-256 · " + v["checksum"])
    if include and v["body"] is not None:
        lines += ["", "## 内容", v["body"]]
        if v["line"] and len(v["body"].encode()) < v["size"]:
            lines.append("（长回复已截取，完整内容见原会话）")
    return "\n".join(lines)
