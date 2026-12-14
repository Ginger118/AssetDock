"""Local, read-only inputs. Message text is never treated as a command or a directory to scan."""
import datetime as dt
import hashlib
import json
import os
import re
import stat
from pathlib import Path
from urllib.parse import unquote

TYPES = {
    "代码": "py pyw js jsx mjs ts tsx vue html css scss rs go java kt swift sql sh ps1 cpp c h cs rb php lua ipynb dart svelte",
    "文档": "md mdx txt doc docx pdf odt rtf pages",
    "设计": "png jpg jpeg webp gif svg fig psd ai sketch bmp avif",
    "表格": "csv tsv xls xlsx numbers parquet",
    "演示": "ppt pptx key odp",
    "影音": "mp3 wav ogg m4a flac mp4 mov mkv webm avi",
    "工具包": "zip 7z rar tar gz dmg exe msi apk",
    "数据": "json yaml yml xml toml",
}
EXT = {s: k for k, v in TYPES.items() for s in v.split()}
TEXT = set((TYPES["代码"] + " md mdx txt csv tsv json yaml yml xml toml svg").split())
SKIP = {"node_modules", "__pycache__", "venv", "vendor", "coverage", "target",
        "runtime", "cache", "caches", "appdata", "windows", "program files", "归档笔记"}
PRIVATE = re.compile(r"(^|[_. -])(secrets?|credentials?|tokens?|passwords?|auth|private[-_]?key|id_rsa|cookies?)([_. -]|$)", re.I)
PREVIEW = 256 * 1024
MAX_LINE = 8 * 1024 * 1024
SOURCES = ["Codex", "WorkBuddy", "Claude Code", "CodeBuddy", "ChatGPT", "Gemini", "本机文件"]


def digest(data):
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


def iso(value=None):
    if value is None:
        d = dt.datetime.now().astimezone()
    elif isinstance(value, (float, int)) or str(value).isdigit():
        f = float(value)
        d = dt.datetime.fromtimestamp(f / 1000 if abs(f) > 10**11 else f, tz=dt.timezone.utc)
    else:
        d = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return d.astimezone().isoformat(timespec="milliseconds")


def normal(path):
    return os.path.normcase(os.path.abspath(path))


def linked(path):
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


def files(root, logs, excluded, errors):
    def error(exc):
        errors.append(f"目录不可读 · {exc.filename}")
    for base, dirs, names in os.walk(root, onerror=error):
        parent = Path(base)
        dirs[:] = [n for n in dirs if not n.startswith((".", "$")) and n.lower() not in SKIP and not PRIVATE.search(n)
                   and not linked(parent/n) and normal(parent/n) not in excluded]
        for n in names:
            path = parent / n
            if n.startswith((".", "~", "$", "assetdock-")) or PRIVATE.search(n):
                continue
            ext = path.suffix[1:].lower()
            if (ext != "jsonl" if logs else ext not in EXT):
                continue
            if not linked(path) and path.is_file():
                yield path


def file_item(path, info, source, project):
    ext = path.suffix[1:].lower()
    preview = None
    with path.open("rb") as f:
        if info.st_size <= PREVIEW and ext in TEXT:
            raw = f.read(PREVIEW + 1)
            checksum = digest(raw)
            try:
                if b"\0" not in raw:
                    preview = raw.decode("utf-8-sig")
            except UnicodeError:
                pass
        else:
            checksum = hashlib.file_digest(f, "sha256").hexdigest()
    after = path.stat()
    if (info.st_size, info.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError("文件正在写入，稍后重试")
    return dict(key="file:"+normal(path), title=path.name, kind=EXT[ext], project=project,
                path=str(path), source=source, at=iso(info.st_mtime), size=info.st_size,
                body=preview, checksum=checksum, line=0, thread="", clock="文件修改时间")


def plain(content):
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    return "\n".join(p if isinstance(p, str) else p["text"] for p in content
                     if isinstance(p, str) or (isinstance(p, dict)
                     and p.get("type") in ("text", "Text", "output_text", "markdown")
                     and isinstance(p.get("text"), str)))


def assistant(event):
    """Return visible assistant content and a preference rank for duplicate Codex events."""
    kind = event.get("type")
    p = event.get("payload") or {}
    if not isinstance(p, dict):
        return "", None, 0
    if kind == "event_msg" and p.get("type") == "item_completed":
        item = p.get("item") or {}
        if item.get("type") == "AgentMessage" and item.get("phase") in (None, "final_answer"):
            return plain(item.get("content")), item.get("id"), 3
    if kind == "event_msg" and p.get("type") == "agent_message" and p.get("phase") in (None, "final_answer"):
        return plain(p.get("message")), p.get("id"), 2
    if kind == "response_item" and p.get("type") == "message":
        item, rank = p, 1
    elif kind in ("message", "assistant", None):
        item, rank = event.get("message") or event, 3
    else:
        return "", None, 0
    if not isinstance(item, dict) or item.get("role", kind) != "assistant":
        return "", None, 0
    if item.get("phase") not in (None, "final_answer") or item.get("channel") not in (None, "final"):
        return "", None, 0
    return plain(item.get("content", item.get("text"))), item.get("id") or event.get("uuid"), rank


def references(text, cwd):
    # Match paths against already indexed files only. Never open a path from a transcript.
    for link, code in re.findall(r"\]\(<?([^)\n>]+)>?\)|\x60([^\x60\n]+)\x60", text):
        s = re.sub(r"(?:#L\d+.*|:\d+(?::\d+)?)$", "", unquote(link or code).strip())
        s = re.sub(r"^file://", "", s)
        if os.name == "nt" and re.match("^/[A-Za-z]:/", s):
            s = s[1:]
        if len(s) > 1000 or "://" in s or "\0" in s or Path(s).suffix[1:].lower() not in EXT:
            continue
        if os.path.isabs(s) or cwd:
            yield digest("file:"+normal(os.path.join(cwd, s)))[:32]


def message_kind(body):
    if "\x60\x60\x60" in body:
        return "代码"
    if re.search(r"提示词|prompt\b", body[:150], re.I):
        return "提示词"
    if re.search(r"策略|方案|路线图|需求文档|架构|规划|设计稿|决策", body[:160]):
        return "方案"
    return "对话成果"


def transcript(path, info, source, errors, activity=None):
    thread, cwd, rows, seen = path.stem, "", [], {}
    broken = 0
    with path.open("rb") as stream:
        i = 0
        while raw := stream.readline(MAX_LINE + 1):
            i += 1
            if len(raw) > MAX_LINE:
                while raw and not raw.endswith(b"\n"):
                    raw = stream.readline(MAX_LINE)
                broken += 1
                continue
            if not raw.strip():
                continue
            try:
                e = json.loads(raw)
                if not isinstance(e, dict):
                    raise ValueError()
                if e.get("type") == "session_meta":
                    meta = e["payload"]
                    if isinstance(meta.get("source"), dict) or meta.get("thread_source") not in (None, "user", "chatgpt_handoff"):
                        return []
                    thread = str(meta.get("id") or meta.get("session_id") or thread)
                    cwd = str(meta.get("cwd") or "")
                    continue
                if activity is not None:
                    event_type=e.get("type")
                    user=e.get("payload") if event_type in ("event_msg","response_item") else e.get("message", e)
                    if isinstance(user,dict) and (user.get("role")=="user" or user.get("type")=="user_message" or event_type=="user"):
                        # Only the date of the user turn is needed. Do not index the prompt.
                        session=str(e.get("sessionId") or e.get("conversation_id") or e.get("thread") or thread)
                        moment=e.get("timestamp") or e.get("at") or e.get("created_at")
                        if moment:
                            key=digest(source+"\0"+session)
                            activity[key]=max(iso(moment),activity.get(key,""))
                        continue
                body, mid, rank = assistant(e)
                body = re.sub(r"<(system-reminder|think|thinking)>.*?</\1>", "", body, flags=re.S).strip()
                if not body or body.startswith(("【造物簿】", "<system-reminder>", "<think>", "<thinking>")) or str(e.get("thread","")).startswith("assetdock-"):
                    continue
                time = e.get("timestamp") or e.get("at") or e.get("created_at")
                at = iso(time or info.st_mtime)
                session = str(e.get("sessionId") or e.get("conversation_id") or e.get("thread") or thread)
                folder = str(e.get("cwd") or cwd)
                checksum = digest(body)
                # Keep each occurrence, merging only its alternate serialized representations.
                seen_key = (session, checksum, rank)
                occurrence = seen.get(seen_key, 0)
                seen[seen_key] = occurrence + 1
                duplicate_key = (session, checksum, occurrence)
                title = re.sub(r"\[([^\]]+)\]\(.+?\)", r"\1", body.splitlines()[0])
                title = re.sub(r"[#*_\x60>]+", "", title).strip()[:80] or "会话产出"
                uid = mid or e.get("uid") or f"line-{i}"
                row = dict(key=f"chat:{source}:{session}:{uid}", title=title, kind=message_kind(body),
                           project=Path(folder).name or source, path=str(path), source=source, at=at,
                           size=len(body.encode()), body=body[:PREVIEW], checksum=checksum, line=i,
                           thread=session, clock="会话时间" if time else "日志修改时间（估计）",
                           refs=list(set(references(body, folder))))
                rows.append((duplicate_key, rank, row))
            except (ValueError, KeyError, AttributeError, TypeError, OverflowError, RecursionError):
                broken += 1
    if broken:
        errors.append(f"{path.name} · 跳过 {broken} 行不完整或超限记录")
    best = {}
    for key, rank, row in rows:
        if rank > best.get(key, (0,))[0]:
            best[key] = rank, row
    return [r for rank, r in best.values()]


def stamp(info):
    return f"{info.st_ino}:{info.st_size}:{info.st_mtime_ns}"


def offline(info):
    return bool(getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_OFFLINE", 4096))
