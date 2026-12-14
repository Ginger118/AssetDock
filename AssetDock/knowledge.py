"""Local topic map. Each index entry remains traceable to a single original record."""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import hmac
import re

SOFTWARE = "软件开发"
TOPICS = [
    (SOFTWARE, "造物簿", r"造物[簿铺]|asset[ _-]?dock|AI\s*(?:产出(?:的)?|数字)?资产管理|资产管理(?:平台|台)|智能资产库"),
    (SOFTWARE, "KnowledgeSync", r"(?:knowledge|knowlege|konwlege)[ _-]?sync(?![a-zA-Z])|知识库同步|知识同步|kbsync"),
    ("系统与工具", "Windows 存储与迁移", r"迁盘|迁移.{0,6}盘|[CDE]\s*盘|输出目录|目录联接|WindowsApps|MSIX|磁盘空间|输出文件夹"),
    ("内容创作", "访谈设计", r"访谈|采访|受访者|播客"),
    ("内容创作", "选题与排期", r"选题|内容排期|发布日历|栏目策划|内容运营"),
    ("内容创作", "文案与脚本", r"文案|分镜|视频脚本|开场白|口播|写稿"),
    ("产品设计", "界面与交互", r"界面设计|设计系统|视觉设计|交互设计|原型图|Figma"),
    ("数据分析", "运营分析", r"看板|转化率|栏目表现|数据分析|数据可视化|同比|环比"),
    ("人工智能", "模型与提示词", r"提示词|大模型|语言模型|prompt\b|模型评测|推理模型"),
    (SOFTWARE, "桌面应用", r"桌面应用|单文件.{0,4}exe|安装程序|Windows.{0,6}打包|系统托盘|WebView2|PyInstaller"),
    (SOFTWARE, "程序设计", r"编程|代码重构|程序设计|调试|单元测试|前端开发|后端开发|数据库|编译器|开发软件|软件开发"),
]
PATTERNS=[(area,name,re.compile(pat,re.I)) for area,name,pat in TOPICS]
SPECIAL = {"造物簿","KnowledgeSync"}
GENERIC = {"","no","new-chat","outputs","本机文件","Codex","WorkBuddy","Claude Code","Gemini","ChatGPT"}
STEPS = [
    ("确定采访问题", r"采访问题|访谈问题|访谈提纲"),
    ("整理访谈发现", r"访谈记录|访谈发现|受访者反馈"),
    ("确定选题", r"收集选题|选题方向|确定选题"),
    ("筛选与去重", r"选题去重|评分表|去重脚本"),
    ("安排发布", r"内容排期|发布日历"),
    ("升级与迁移", r"升级验收|迁移和复测|迁移和验证|备份.{0,5}迁移|接管|升级后"),
    ("核对迁移结果", r"迁移成功|检查结果"),
    ("调整输出位置", r"目录迁移|目录联接|迁移输出"),
    ("理解安装机制", r"安装机制|MSIX|封装与安装"),
    ("定位文件和目录", r"默认输出|文件位置|存放位置|输出文件夹"),
    ("梳理产品边界", r"两个独立|双产品|产品方案|产品决策|功能规划|需求文档"),
    ("完善桌面交互", r"系统托盘|侧边栏|边栏|独立窗口|桌面窗口|交互设计"),
    ("排查运行环境", r"排查|故障|错误|失败|异常|报错"),
    ("打包与验收", r"本机验收|封装|打包|交付记录|安装包|Portable|Windows.{0,8}zip|Setup.exe|BuildKit"),
    ("接入数据来源", r"connectors|来源适配|会话采集"),
    ("建立版本索引", r"library.py|版本管理|版本追踪|版本对比|内容指纹"),
    ("联通知识库", r"bridge\.py|同步适配|收件箱|Obsidian|飞书"),
    ("验证核心流程", r"test_|回归测试|自检|单测|检查表|测试脚本|验收"),
    ("设计与实现", r"开发|实现|编写|代码|脚本|原型|设计"),
    ("形成可用版本", r"完成了|交付|发布|已上线|定稿|已经做好"),
    ("整理方法", r"指南|步骤|方法|教程|流程|模板|清单"),
]
PURPOSES = [
    (r"^(?:test_|.*\.test\.|.*\.spec\.)","执行自动化测试，检查修改后原有功能是否仍然可用。"),
    (r"^(?:setup|install)\.","配置安装环境和应用依赖。"),
    (r"^(?:main|app|index)\.","组织程序入口，负责初始化并启动主要功能。"),
    (r"^(?:build|package|release)[_.]","组织构建和打包步骤，生成可交付的程序文件。"),
    (r"^(?:config|settings)\.","管理应用配置和默认参数。"),
    (r"^(?:database|db|storage)\.","负责读写和保存应用数据。"),
]


def detect(text):
    hits=[]
    for index,(area,topic,rx) in enumerate(PATTERNS):
        match=rx.search(text)
        if match:
            hits.append((0 if topic in SPECIAL else 1,match.start(),index,area,topic))
    return min(hits)[3:] if hits else None


def purpose(row,body):
    if row["note"]:
        return row["note"]
    title=row["title"]
    if row["thread"]:
        return row["reason"] if row["label"] not in ("普通问答","待评估") else title
    if row["kind"]=="代码" and row["label"] in {"实现参考","持续迭代","参考数据","可复用","可交付","自动化","决策依据","提示词","待评估"}:
        first=next((s for s in body.splitlines()[:12] if s.strip() and not s.startswith(("#!","// @","# -*-"))),"")
        if first.lstrip().startswith(('"""',"'''","#","//","/*","<!--")):
            text=first.strip(" #/*'\"<>!-")
            if len(text)>6 and "copyright" not in text.lower():
                return text[:140]
        for pattern,explanation in PURPOSES:
            if re.search(pattern,title,re.I):
                return explanation
        functions=re.findall(r"(?m)^\s*(?:async\s+)?(?:def|function|class|func)\s+([\w]+)",body)
        if functions:
            return "主要入口为 "+"、".join(functions[:4])+"。可在详情补充用途。"
        return "尚未识别具体用途，可在详情补充说明。"
    return row["reason"]


def classify(rows,excerpts,overrides):
    votes=defaultdict(Counter)
    direct={}
    for row in rows:
        aid=row["id"]
        body=excerpts.get(aid,"")
        chat=bool(row["thread"])
        bucket="对话" if chat else row["kind"]
        row["bucket"]=bucket
        row["purpose"]=purpose(row,body)
        primary=detect(row["project"]+" "+row["title"])
        candidate=primary or detect(body[:720] if chat else "")
        key=(row["source"],row["thread"]) if chat else ("file",str(Path(row["path"]).parent))
        direct[aid]=(key,primary,candidate)
        if candidate:
            votes[key][candidate]+= (4 if candidate[1] in SPECIAL else 1)*(3 if primary else 1)
    for row in rows:
        aid=row["id"]
        key,primary,candidate=direct[aid]
        best=votes[key].most_common(1)
        context=best[0][0] if best else None
        selected=primary or context or candidate
        if context and (context[1] in SPECIAL or (row["thread"] and (not primary or primary[1]=="程序设计"))):
            if not primary or primary[1] not in SPECIAL:
                selected=context
        if not selected:
            area={"代码":SOFTWARE,"工具包":SOFTWARE,"设计":"产品设计","影音":"内容创作",
                  "数据":"数据分析","表格":"数据分析","提示词":"人工智能"}.get(row["bucket"],"待归类")
            project=row["project"]
            selected=(area,project if project not in GENERIC else {"对话":"综合探索","文档":"资料整理"}.get(row["bucket"],row["bucket"]))
        row["area"],row["topic"]=overrides.get(aid,selected)
        row["manual"]=aid in overrides
        title=row["title"]+" "+row["label"]
        row["step"]=next((step for step,regex in STEPS if re.search(regex,title,re.I)),None)
        if not row["step"]:
            row["step"]=next((step for step,regex in STEPS if re.search(regex,excerpts.get(aid,"")[:270],re.I)),
                "初步了解" if row["thread"] else row["bucket"])
    return rows


def annotate(lib,rows):
    excerpts={aid:body or "" for aid,body in lib.db.execute(
        """SELECT a.id,substr(v.body,1,1500) FROM assets a JOIN versions v
           ON a.id=v.asset AND a.current=v.num WHERE a.thread<>'' OR a.kind='代码'""")}
    return classify(rows,excerpts,lib.get("placements",{}))


def move(lib,ids,area,topic):
    if not isinstance(ids,list) or not ids or not all(isinstance(i,str) for i in ids):
        raise ValueError("请选择资产")
    if not all(isinstance(s,str) and len(s.strip())<=60 and (not s or s.strip().isprintable()) for s in (area,topic)):
        raise ValueError("方向和主题各限 60 个字符")
    if bool(area.strip())!=bool(topic.strip()):
        raise ValueError("请同时填写研究方向和主题")
    valid={r[0] for r in lib.db.execute("SELECT id FROM assets")}
    if set(ids)-valid:
        raise ValueError("部分记录已变化，请重新选择")
    mapping=lib.get("placements",{})
    for aid in ids:
        if area.strip():mapping[aid]=[area.strip(),topic.strip()]
        else:mapping.pop(aid,None)
    with lib.db:lib.put("placements",mapping)

def manifest(lib,code):
    """The pairing secret stays in memory. Only current, available stars are compared."""
    if not isinstance(code,str) or not re.fullmatch("[0-9a-f]{32}",code):
        raise ValueError("请使用第一台设备生成的 32 位配对码")
    def sign(data):
        return hmac.new(bytes.fromhex(code),data.encode("utf8"),hashlib.sha256).hexdigest()
    rows=lib.db.execute("""SELECT a.thread,a.title,a.source,v.checksum
        FROM assets a JOIN versions v ON a.id=v.asset AND a.current=v.num
        WHERE a.star=1 AND a.missing=0""")
    entries=set()
    for thread,title,source,checksum in rows:
        label="chat:"+source+"|"+thread if thread else "file:"+title.casefold()
        entries.add(sign("v1|"+label+"|"+checksum))
    return {"format":"assetdock-preview-1","space":sign("space-v1"),"entries":sorted(entries)}
