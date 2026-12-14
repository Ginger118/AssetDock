"""朝花夕拾. Derive a daily reading list from the local index, without touching the outbox."""
import datetime as dt
import re
from collections import defaultdict, deque
from connectors import digest

DAYS = (1, 3, 7, 14, 30, 60, 90)
DEFAULTS = {"days": 14, "count": 3, "popup": True}
SIGNALS = [
    ("有未勾选事项", r"^\s*(?:[-*+]|\d+[.)、])?\s*\[ \]\s*\S"),
    ("还有待办", r"待办(?:事项)?[：:]|未完成|尚未(?:完成|解决|实现|验证|测试|确认|安排|补齐|提交|整理)|还没(?:有)?(?:完成|做|确认|整理|定|选|验证|解决)|还剩(?![下余 ]*[0零])|剩下(?:的|一|两|三)|有待(?:确认|核实|解决|完善)|待(?:完成|确认|补充|核实|验证|跟进|处理|定稿|完善|解决|测试)|\b(?:todo|unfinished|still pending|not yet (?:done|tested|finished))\b"),
    ("留了下一步", r"下(?:次|周|个月|一步)(?:再|做|补|完成|安排|验证|确认|尝试|处理|检查|跟进|要|先|继续|可以|准备|计划|是|我们|[：:，, ])|之后再(?:做|补|继续)|回头(?:再|要)|稍后(?:再|继续)|明天(?:再|继续|要)|后续(?:需要|还要|再|待|继续)|接下来(?:还要|需要|先|准备)|\b(?:next steps?|next time|follow up|to be continued)\b"),
    ("等一个结果", r"还需(?:要)?(?:确认|补|验证|测试|收集|检查|整理|提供|决定|选择)|仍需|只差|卡在|等待(?:你|对方|反馈|确认|回复|审批)|\b(?:waiting for|blocked by|still need to)\b"),
]
SIGNALS = [(why, re.compile(pattern, re.I)) for why, pattern in SIGNALS]
CLOSED = re.compile(r"全部做完|全部完成|已无待办|已经?全部(?:处理|解决|搞定)|已(?:经)?(?:完成|解决|关闭|处理完|取消|验收|结项|收尾)|完结|不再继续|不用再|无需(?:再|跟进|继续|处理)|已放弃|没有(?:其他|剩余)?待办|无未完成|\b(?:all done|resolved|cancelled|completed|nothing left)\b", re.I)
IGNORE = re.compile(r"\[[xX✓]\]|^(?:如果|若你|例如|举例|假如|假设|示例|比如|你可以随时|如有需要|if you|for example)|(?:没有|不存在|已无|并无|无)(?:任何|其他|剩余|更多)?(?:未完成|待办|待处理|下一步|待确认)|无需等待|无需确认|未完成项[为：: ]*0|下次再见|下次可以继续聊|未完成项为零|我(?:还)?可以(?:继续)?帮你",re.I)
PRIVATE = re.compile(r"(?i)(?:password|passwd|authorization|api[ _-]?key|access[ _-]?token|secret|bearer|密码|密钥|验证码|口令|sk-[a-z0-9_-]{10,}|gh[pousr]_[a-z0-9_]{10,}|[\w.+-]+@[\w.-]+\.\w+|(?:[a-z]:[\\/]|/Users/|/home/)|https?://|\d{11,})")
PREFIX = re.compile(r"^(?:(?:[-+*#]|\d+[.)、])\s*|\[ \]\s*)+")
KS = re.compile(r"^<!-- knowledge-sync:[a-f0-9]{16} -->\s*# ([^\n]+)\s*\n+([^\n]{1,60}) · (\d{4}-\d\d-\d\d)\s*$", re.M)
BLOCK = re.compile(r"^<!-- ks:[a-f0-9]{64} -->\s*## (\d\d:\d\d) · (我|助手)\s*\n", re.M)


def day():
    return dt.date.today()


def local_time(stamp):
    return dt.datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone()


def compact(text, limit):
    value = " ".join(text.split()).strip("# *~\x60>—")
    return value if len(value) <= limit else value[:limit-1].rstrip()+"…"


def signal(body):
    """Only explicit, still open statements. Ignore examples, quotes and program listings."""
    pending = None
    fence = False
    heading = ""
    for raw in body.splitlines():
        if raw.lstrip().startswith(("\x60\x60\x60", "~~~")):
            fence = not fence
            continue
        if fence or raw.lstrip().startswith((">", "<!--")):
            continue
        raw = raw[:700].replace("**","").replace("\x60","").strip()
        if not raw:
            continue
        if raw.startswith(("- [x]", "- [X]")):
            heading = ""
            continue
        if re.fullmatch(r"[\s#]*(?:下一步|待办(?:事项)?|下次继续|Next steps?|TODO)[：:]?", raw, re.I):
            heading = "下一步"
            continue
        if heading:
            raw = heading + "：" + PREFIX.sub("", raw)
            heading = ""
        for part in re.split(r"[。！？!?；;]+|(?<=\.)\s+", raw):
            line = part.strip(" \t#*")
            if not line or IGNORE.search(line) or PRIVATE.search(line):
                continue
            closed = CLOSED.search(line)
            if closed:
                pending = None
                # A completed milestone can be followed by a separate unfinished task.
                clauses = re.split(r"[,，]|但是|不过|但|(?:\s+but\s+)",line[closed.end():],maxsplit=1,flags=re.I)
                line = clauses[1].strip() if len(clauses)>1 else ""
            for reason, rx in SIGNALS:
                found = rx.search(line)
                if not found:
                    continue
                clean = PREFIX.sub("",line).strip()
                if len(clean)<5 or re.fullmatch(r"(?:下一步|待办|下次继续|未完成|TODO)[：:，, ]*",clean,re.I):
                    continue
                if len(clean)>110:
                    clean=clean[max(0,found.start()-20):]
                pending = (reason,compact(clean,110))
                break
    return pending


def keywords(title, evidence, body):
    """Contiguous words from the original record are easier to find than generated tags."""
    result=[]
    for text in (title, evidence):
        if not text or PRIVATE.search(text):
            continue
        text=re.sub(r"^(?:下(?:一步|次|周)|还需(?:要)?|待办事项|待办|尚未|还没|需要|TODO)[：:，, ]*(?:继续|先|再)?", "", text,flags=re.I)
        phrases=re.findall(r"[A-Za-z][A-Za-z0-9_.+-]{2,25}|[\u3400-\u9fff]{2,16}",text)
        if phrases:
            for phrase in sorted(phrases,key=len,reverse=True):
                if phrase in body and phrase not in result and phrase not in ("下一步","待确认","未完成","待办","综合探索","还需要","待归类","下次继续"):
                    result.append(phrase)
                    break
    return result[:3]


def archived(text):
    """Only recognize an already indexed, explicitly selected KnowledgeSync note."""
    text=text.replace("\r\n","\n")
    header = KS.match(text)
    if not header:
        return None
    blocks=list(BLOCK.finditer(text))
    if not blocks:
        return None
    last=blocks[-1]
    try:
        stamp=local_time(header[3]+"T"+last[1])
    except (ValueError, OverflowError, OSError):
        return None
    body='\n'.join(line[2:] for line in text[last.end():].splitlines() if line.startswith('> ')) if last[2]=='助手' else ''
    return header[2].strip(),header[1].strip(),stamp,body.strip()


def candidates(lib, items, today, threshold, older=None):
    latest, copies, updates = {},set(),{}
    by_id={r["id"]:r for r in items}
    for row in items:
        if not row["thread"]:
            continue
        key=(row["source"],row["thread"])
        stamp=local_time(row["at"])
        if key not in latest or stamp>latest[key][0]:
            latest[key]=(stamp,row)
    # Use the log line as a tie-breaker for clients that stamp an entire turn at once.
    lines={}
    for aid,checksum,line in lib.db.execute("""SELECT a.id,v.checksum,v.line FROM assets a JOIN versions v
          ON a.id=v.asset AND a.current=v.num WHERE a.thread<>''"""):
        row=by_id.get(aid)
        if not row:
            continue
        key=(row["source"],row["thread"])
        copies.add((row["source"],checksum))
        if row["at"]==latest[key][1]["at"] and line>lines.get(key,-1):
            latest[key]=(latest[key][0],row)
            lines[key]=line
    for key,stamp in lib.db.execute("SELECT conversation,MAX(at) FROM conversation_activity GROUP BY conversation"):
        updates[key]=local_time(stamp)
    for aid,stamp in lib.db.execute("""SELECT l.reply,MAX(v.at) FROM links l JOIN assets a ON a.id=l.file
              JOIN versions v ON v.asset=a.id AND a.current=v.num WHERE a.missing=0 GROUP BY l.reply"""):
        row=by_id.get(aid)
        if row and row["thread"]:
            key=digest(row["source"]+"\0"+row["thread"])
            updated=local_time(stamp)
            if (today-updated.date()).days<threshold:
                updates[key]=max(updated,updates.get(key,updated))

    notes={}
    for aid,text in lib.db.execute("""SELECT a.id,v.body FROM assets a JOIN versions v ON a.id=v.asset AND a.current=v.num
            WHERE a.thread='' AND a.kind='文档' AND substr(v.body,1,19)='<!-- knowledge-sync'"""):
        note=archived(text)
        if not note or aid not in by_id:
            continue
        source,title,stamp,body=note
        key=(source,title)
        if key not in notes or stamp>notes[key][0]:
            notes[key]=(stamp,by_id[aid],body)

    def records():
        for (source,thread),(stamp,row) in latest.items():
            key=digest(source+"\0"+thread)
            if updates.get(key,stamp)>stamp:
                # Skip subsequent user turns and recently modified linked outputs.
                continue
            if (today-stamp.date()).days<threshold:
                continue
            result=lib.db.execute("SELECT body FROM versions WHERE asset=? AND num=?",(row["id"],row["current"])).fetchone()
            if result is None:
                continue
            body=result[0]
            yield row,source,stamp,row["title"],body,key,False
        for (source,title),(stamp,row,body) in notes.items():
            if body.startswith("【造物簿】") or any((source,digest(v)) in copies for v in (body,body.replace("\n","\r\n"))):
                continue
            yield row,source,stamp,title,body,digest("archive\0"+source+"\0"+title),True

    for row,source,stamp,title,body,key,archive in records():
        age=(today-stamp.date()).days
        if row["missing"] or age<threshold or not body:
            continue
        clue=signal(body)
        if not clue and older is None:
            continue
        reason,evidence=clue or ("仅按时间回看","")
        title=compact(title,58) if title and not PRIVATE.search(title[:140]) else ""
        topic=row["topic"] if not PRIVATE.search(row["topic"]) else ""
        words=keywords(title,evidence,body)
        if not words or PRIVATE.search(source):
            continue
        if not title or title==evidence or title in ("下一步","待办","待办事项"):
            title=topic if topic not in ("","综合探索","待归类") else words[0]
        card=dict(id=row["id"],key=digest(key+"\0"+digest(body)),source=source,title=title,topic=topic,
                  at=stamp.date().isoformat(),age=age,reason=reason,evidence=evidence,words=words,
                  archive=archive,star=bool(row["star"]))
        if clue:
            yield card
        else:
            older.append(card)


def daily(lib,items,today=None):
    today=today or day()
    prefs={**DEFAULTS,**lib.get("revisit-prefs",{})}
    actions=lib.get("revisit-actions",{})
    groups=defaultdict(list)
    held,older=[],[]
    for card in candidates(lib,items,today,prefs["days"],older):
        status=actions.get(card["key"],"")
        if status=="done" or status>today.isoformat():
            held.append(dict(card,status=status))
        else:
            groups[card["topic"] or card["source"]].append(card)
    # Round-robin by topic. Same input on the same local day gives the same order.
    seed=today.toordinal()
    branches=[]
    for name,group in sorted(groups.items()):
        group.sort(key=lambda c:(not c["star"],-c["age"],c["key"]))
        start=seed%len(group)
        branches.append(deque(group[start:]+group[:start]))
    if branches:
        start=seed%len(branches)
        branches=branches[start:]+branches[:start]
    ranked=[]
    while branches:
        ranked.extend(group.popleft() for group in branches)
        branches=[group for group in branches if group]
    return dict(date=today.isoformat(),prefs=prefs,cards=ranked,held=held,older=sorted(older,key=lambda c:c["age"]))


def change(lib,items,request):
    mode=request["action"]
    if mode=="settings":
        opts=request["prefs"]
        if (not isinstance(opts,dict) or type(opts.get("days")) is not int or opts["days"] not in DAYS
                or type(opts.get("count")) is not int or not 1<=opts["count"]<=5 or type(opts.get("popup")) is not bool):
            raise ValueError("请检查间隔、条数和启动提醒设置")
        with lib.db:
            lib.put("revisit-prefs",{k:opts[k] for k in DEFAULTS})
        return
    if mode not in ("tomorrow","week","done","restore"):
        raise ValueError("不支持的提醒操作")
    key=request["key"]
    listing=daily(lib,items)
    if not any(c["key"]==key for c in listing["cards"]+listing["held"]):
        raise ValueError("这段对话已有变化，请刷新推荐")
    actions=lib.get("revisit-actions",{})
    if mode=="restore":
        actions.pop(key,None)
    elif mode=="done":
        actions[key]="done"
    else:
        actions[key]=(day()+dt.timedelta(days=7 if mode=="week" else 1)).isoformat()
    with lib.db:
        lib.put("revisit-actions",actions)
