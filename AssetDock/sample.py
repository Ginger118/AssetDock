"""Fictional, local demo assets in a separate database. All text examples can be opened."""
import datetime as dt
from pathlib import Path
from connectors import digest, iso, EXT


EXAMPLES = [
    ("选题雷达 · 自动去重脚本.py","Codex","选题工作台",[12,7,3,0],"自动化", "按标题去空格、忽略大小写去重。保留首个选题，周一整理选题池时直接运行。",
     "def unique_topics(items):\n    seen = set()\n    for title in items:\n        key = ''.join(title.lower().split())\n        if key and key not in seen:\n            seen.add(key)\n            yield title\n"),
    ("十二月内容排期.csv","WorkBuddy","内容运营",[8,2,0],"参考数据","对齐发布日期、栏目和稿件状态，减少临时调度。","日期,栏目,题目,进度\n12-03,效率实验,用一条命令整理选题,已发布\n12-10,好用工具,找回被遗忘的草稿,校对中\n12-17,幕后,如何管理自己的素材库,待撰写"),
    ("播客访谈提纲 · 独立开发者.md","Claude Code","创作者访谈",[0],"可复用","","# 独立开发者访谈\n\n1. 哪一次重复劳动让你决定做自己的产品？\n2. 第一个用户是怎么找到你的？\n3. 哪个功能你决定不做，为什么？\n4. 如果从头开始，你会怎样安排第一周？"),
    ("知识库同步 · 发布检查表.md","Codex","知识库同步",[11,9,5,1],"可交付","每次发布前用同一张表检查升级与回滚，避免漏掉用户已有的笔记。","# 发布前检查\n\n- [ ] 在空目录做全新安装\n- [ ] 从上一版升级，确认旧笔记仍可编辑\n- [ ] 重复投递同一条测试数据，确认没有重复\n- [ ] 断网后恢复并确认待传记录归零"),
    ("封面文案提示词.md","ChatGPT","内容运营",[6,1],"提示词","","请为给定主题写三组封面文案。\n每组包含一个 12 字以内的主标题和一条可验证的好处。分别从问题、经验和数字切入，不使用夸张承诺。"),
    ("产品访谈记录模板.md","WorkBuddy","创作者访谈",[4,2],"可复用","","# 访谈记录\n\n## 最近一次遇到这个问题的场景\n\n## 目前的解决办法与耗时\n\n## 受访者原话\n\n## 需要进一步求证的假设"),
    ("素材命名规则.md","Claude Code","内容运营",[13,11,6,2],"可复用","","按「日期_主题_用途」命名。原件与导出版分开放。每张外部图片保留来源说明。"),
    ("文章目录生成器.js","Codex","选题工作台",[10,8,5,3],"实现参考","","export function headings(markdown) {\n  return markdown.split('\\n').filter(line => /^#{1,3} /.test(line));\n}"),
    ("本月栏目表现.csv","WorkBuddy","内容运营",[9,5,4],"参考数据","","栏目,阅读,收藏\n效率实验,3480,205\n创作者访谈,2532,141\n幕后,973,84"),
    ("离线优先架构方案.md","Claude Code","知识库同步",[12,8,6],"决策依据","先保留原文，再独立重试各个目标。网络异常时也能在本机找回内容。","# 本地优先\n\n笔记写入本机目录，投递任务记录目标和内容指纹。每个目标独立记录结果。"),
    ("选题评分表.csv","ChatGPT","选题工作台",[11,7],"参考数据","","题目,读者需求,制作成本,经验深度\n旧文复用,5,2,4\n远程访谈,3,4,5"),
    ("归档目录扫描器.py","Codex","知识库同步",[12,10,9],"实现参考","","from pathlib import Path\n\ndef notes(root):\n    return sorted(Path(root).rglob('*.md'))"),
    ("视频开场白模板.md","ChatGPT","内容运营",[12],"可复用","","上一期我们用了一个小时整理素材。今天从同一个目录开始，看看如何只用五分钟。"),
    ("栏目调研摘要.md","WorkBuddy","创作者访谈",[13],"参考数据","","受访者最常提到的问题是找不到以前做过的案例。下一次访谈重点了解大家如何查找旧版本。"),
]


# Fictional threads in the demo database, each backed by a readable local text file.
TRAILS = [
    ("知识库同步", "Codex", [
        (11,"梳理离线同步的产品方案","先把笔记存到电脑，网络恢复后再投递。"),
        (6,"编写 Obsidian 收件箱适配器","把带来源和时间的内容写成 Markdown，便于从笔记回看原文。"),
        (1,"验证断网重试与发布检查表","用同一张测试卡片重复投递，核对笔记库里只出现一条。")]),
    ("选题工作台","WorkBuddy",[
        (10,"收集选题方向","读者来信和上周的评论里，大家都问到了旧稿如何复用。"),
        (4,"为栏目设计选题去重脚本","先统一标题的空格和大小写，整理出一份候选清单。"),
        (0,"按周安排内容排期","周三发旧稿整理教程，周五分享采访后的复盘。")]),
    ("创作者访谈","Claude Code",[
        (9,"确定采访问题","请嘉宾回忆最近一次整理素材的真实经历。"),
        (2,"整理访谈发现","四位受访者都提到过重复写提纲，下一期可以分享访谈模板。")])
]


def seed(lib):
    if not lib.get("trails"):
        now=dt.datetime.now().astimezone()
        with lib.db:
            for i,(project,source,entries) in enumerate(TRAILS):
                path=lib.root/"示例原件"/project/"讨论摘录.txt"
                path.parent.mkdir(parents=True,exist_ok=True)
                texts=[]
                for j,(day,title,text) in enumerate(entries):
                    body=title+"。"+text
                    texts.append(body)
                    lib.record(dict(key=f"samplechat:{i}-{j}",title=title,source=source,project=project,
                                    kind="对话成果",path=str(path),at=iso(now-dt.timedelta(days=day)),
                                    body=body,size=len(body.encode()),checksum=digest(body),line=j+1,
                                    thread=f"demo-{i}",clock="示例时间"))
                if not path.exists():
                    path.write_text("\n".join(texts),encoding="utf-8")
            lib.put("trails",True)
    if not lib.get("revisit-seed"):
        examples=[
            ("创作者访谈","WorkBuddy",35,"给外婆录一期口述故事","采访提纲已经写好。下一步，和外婆约个安静的下午，试录十分钟。"),
            ("选题工作台","Codex",21,"旧照片整理成旅行手账","照片按地点分好了，还没选出扉页要用的三张合照。"),
            ("知识库同步","Codex",48,"给旧书摘补上页码","导入格式已经定好。下次继续核对两本书的页码，再试着导入第一章。"),
            ("创作者访谈","Claude Code",18,"给街角的面包店做一次访谈","提纲还需确认店主方便接受采访的时间。"),
            ("选题工作台","WorkBuddy",62,"周末骑行路线小册","已经记下沿途的补水点。待办：骑一遍河畔路线，记录需要下车的路口。"),
            ("知识库同步","Codex",27,"把家庭菜谱整理进笔记库","还剩最后一步，把纸上的配料表换算成两人份。")]
        with lib.db:
            now=dt.datetime.now().astimezone()
            for i,(project,source,days,title,text) in enumerate(examples):
                path=lib.root/"示例原件"/"朝花夕拾"/(title+".txt")
                path.parent.mkdir(parents=True,exist_ok=True)
                body=title+"\n"+text
                if not path.exists():path.write_text(body,encoding="utf8")
                lib.record(dict(key=f"flower:{i}",title=title,source=source,project=project,kind="对话成果",
                                path=str(path),at=iso(now-dt.timedelta(days=days)),body=body,
                                size=len(body.encode()),checksum=digest(body),line=1,thread=f"flower-{i}",clock="示例时间"))
            lib.put("revisit-seed",True)
    if lib.get("seed"):
        return
    now = dt.datetime.now().astimezone()
    with lib.db:
        for i, (title, source, project, days, label, note, body) in enumerate(EXAMPLES):
            path = lib.root/"示例原件"/project/title
            path.parent.mkdir(parents=True, exist_ok=True)
            for j, day in enumerate(days):
                at = iso((now-dt.timedelta(days=day)).replace(hour=16-i%8, minute=(42+13*i)%60, second=0, microsecond=0))
                content = body
                if j < len(days)-1:
                    content = "\n".join(body.splitlines()[:max(1, len(body.splitlines())-len(days)+1+j)])
                    if content == body or j:
                        content += f"\n\n草稿记录 {j+1}"
                lib.record(dict(key="sample:"+title, title=title, kind=EXT[path.suffix[1:]], project=project,
                                source=source, at=at, body=content, path=str(path), line=0, thread="",
                                size=len(content.encode()), checksum=digest(content), clock="示例时间"))
            if not path.exists():
                path.write_bytes(body.encode())
            lib.db.execute("UPDATE assets SET star=?,note=?,label=? WHERE title=?", (bool(note),note,label,title))
        lib.put("seed", True)
