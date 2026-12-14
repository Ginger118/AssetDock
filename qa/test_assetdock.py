"""Offline smoke and regression tests. Never uses the user's chat or sync data."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"AssetDock"))
import app
import bridge
import connectors
import knowledge
import revisit
import datetime as dt
from library import Library, markdown


class IndexTests(unittest.TestCase):
    def setUp(self):
        (ROOT/"build").mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=ROOT/"build")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.lib = Library(self.base/"db")
        self.addCleanup(self.lib.close)
        self.ks = self.base/"KnowledgeData"
        (self.ks/"inbox").mkdir(parents=True)
        self.cfg = dict(product="personal-knowledge-sync",start_day="2020-01-01",route="obsidian",
                        watch_chatgpt_downloads=False)
        (self.ks/"config.json").write_text(json.dumps(self.cfg))
        self.docs = self.base/"我的项目"
        self.docs.mkdir()
        self.doc = self.docs/"自动化流程.md"
        self.doc.write_text("初始正文",encoding="utf-8")
        self.logs = self.base/"logs"
        self.logs.mkdir()
        self.log = self.logs/"例子.jsonl"
        self.roots()

    def roots(self, source="WorkBuddy"):
        with self.lib.db:
            self.lib.put("roots",[dict(path=str(self.docs),source="本机文件",logs=False),
                                  dict(path=str(self.logs),source=source,logs=True)])

    def logs_write(self, *events):
        self.log.write_bytes(b"".join(json.dumps(e).encode()+b"\n" for e in events))

    def configure(self, **kw):
        bridge.configure(self.lib,dict(bridge.inspect(self.ks),enabled=True,**kw))

    def test_snapshot_and_revert(self):
        self.assertEqual(self.lib.scan()["count"],1)
        self.assertEqual(self.lib.scan()["opened"],0)
        a=self.lib.items()[0]
        self.lib.mark(a["id"],True,"长期复用")
        self.doc.write_text("更新流程！",encoding="utf-8")
        self.assertEqual(self.lib.scan()["count"],1)
        self.assertIn("+更新流程！",self.lib.detail(a["id"])["diff"])
        self.doc.write_text("初始正文",encoding="utf-8")
        self.lib.scan()
        self.assertEqual(self.lib.items()[0]["current"],3)
        self.doc.unlink()
        self.lib.scan()
        d=self.lib.detail(a["id"],2)
        self.assertTrue(d["missing"] and d["star"] and not d["exists"])
        self.assertIn("长期复用",markdown(d))
        self.assertEqual(d["version"]["body"],"更新流程！")

    def test_skip_sensitive_and_binary(self):
        (self.docs/".env").write_text("skip")
        (self.docs/"credentials.json").write_text("skip")
        (self.docs/"token.txt").write_text("skip")
        (self.docs/"node_modules").mkdir()
        (self.docs/"node_modules/lib.js").write_text("skip")
        (self.docs/"image.png").write_bytes(b"binary")
        (self.docs/"big.txt").write_bytes(b"a"*300000)
        self.assertEqual(self.lib.scan()["count"],3)
        for a in self.lib.items():
            if a["kind"]=="设计" or a["title"]=="big.txt":
                self.assertIsNone(self.lib.detail(a["id"])["version"]["body"])

    def test_named_versions(self):
        for name in ["稿件_v2.md","稿件_v10.md","稿件第1版.md","其他_v1.md","稿件_v9.txt"]:
            (self.docs/name).write_text("same bytes")
        self.lib.scan()
        a=next(a for a in self.lib.items() if a["title"]=="稿件第1版.md")
        self.assertEqual([f["title"] for f in self.lib.detail(a["id"])["siblings"]],["稿件_v10.md","稿件_v2.md"])
        self.assertEqual(len(self.lib.items()),6)

    def test_workbuddy(self):
        msg=dict(type="message",id="reply1",sessionId="s1",cwd=str(self.docs),timestamp=1782828714330,
                 role="assistant",content=[dict(type="output_text",text="完成 [说明](自动化流程.md)"),
                                          dict(type="thinking",text="discard")])
        self.logs_write(dict(msg,role="user"),dict(msg,type="reasoning"),msg)
        self.assertEqual(self.lib.scan()["count"],2)
        a=next(a for a in self.lib.items() if a["thread"])
        d=self.lib.detail(a["id"])
        self.assertEqual(d["version"]["at"],connectors.iso(1782828714.33))
        self.assertEqual(d["version"]["line"],3)
        self.assertNotIn("discard",markdown(d))
        self.assertEqual(d["related"][0]["title"],self.doc.name)
        self.assertEqual(self.lib.detail(d["related"][0]["id"])["related"][0]["id"],a["id"])

    def codex(self):
        self.roots("Codex")
        body="已交付 · 自动化脚本"
        def event(k,**fields):
            return dict(type=k,timestamp="2026-10-01T01:02:03Z",payload=fields)
        self.logs_write(event("session_meta",id="t",cwd=str(self.docs)),
                        event("event_msg",type="agent_message",message="progress",phase="commentary"),
                        event("response_item",type="message",role="assistant",content=[dict(type="output_text",text=body)]),
                        event("event_msg",type="agent_message",message=body),
                        event("event_msg",type="item_completed",item=dict(type="AgentMessage",id="msg",phase="final_answer",
                              content=[dict(type="Text",text=body)])))
        return self.lib.scan()

    def test_dedupe(self):
        self.assertEqual(self.codex()["count"],2)
        m=next(a for a in self.lib.items() if a["thread"])
        self.assertEqual(self.lib.detail(m["id"])["version"]["line"],5)
        with self.log.open("ab") as f:f.write(b'{"broken":')
        self.assertEqual(self.lib.scan()["failed"],1)
        self.assertEqual(self.lib.scan()["count"],0)
        self.assertEqual(len(self.lib.items()),2)

    def test_auto_off_and_changed_route(self):
        self.lib.scan()
        a=self.lib.items()[0]
        self.lib.mark(a["id"],True,"ok")
        bridge.auto(self.lib)
        self.assertEqual(list((self.ks/"inbox").iterdir()),[])
        self.configure(auto=True)
        bridge.auto(self.lib)
        bridge.auto(self.lib)
        files=list((self.ks/"inbox").iterdir())
        self.assertEqual(len(files),1)
        text=files[0].read_text(encoding="utf-8")
        self.assertNotIn("初始正文",text)
        self.assertNotIn(str(self.docs),text)
        self.doc.write_text("改版 2",encoding="utf-8")
        self.lib.scan()
        bridge.auto(self.lib)
        self.assertEqual(len(list((self.ks/"inbox").iterdir())),2)
        (self.ks/"config.json").write_text(json.dumps(dict(self.cfg,route="feishu")))
        with self.assertRaises(ValueError):bridge.auto(self.lib)
        bridge.configure(self.lib, {"enabled":False})
        with self.assertRaises(ValueError):bridge.payload(self.lib,a["id"],1)

    def test_preview_guard_and_handoff(self):
        self.codex()
        self.configure(content=True)
        a=next(a for a in self.lib.items() if a["thread"])
        p=bridge.payload(self.lib,a["id"],1)
        self.lib.mark(a["id"],True,"说明变更")
        with self.assertRaises(ValueError):bridge.send(self.lib,a["id"],1,p["key"])
        for a in self.lib.items():
            p=bridge.payload(self.lib,a["id"],1)
            bridge.send(self.lib,a["id"],1,p["key"])
            bridge.send(self.lib,a["id"],1,p["key"])
        self.assertEqual(len(list((self.ks/"inbox").iterdir())),2)
        packet=json.loads(next((self.ks/"inbox").glob("*.kbsync.json")).read_bytes())
        self.assertEqual(packet["source"],"Codex")
        self.assertIn("已交付",packet["messages"][0]["text"])
        if "KS_TEST_CODE" in os.environ:
            # Local copy of KnowledgeSync 2.5.1. Redirect its home and sinks to our disposable fixture.
            sys.path.insert(0, os.environ["KS_TEST_CODE"])
            import core, sources, sinks
            db=core.connect(self.ks)
            try:
                with mock.patch.object(Path,"home",return_value=self.base/"blank"):
                    self.assertEqual(sources.scan(self.ks,self.cfg,db),2)
                    sources.scan(self.ks,self.cfg,db)
                entries=list(db.execute("SELECT * FROM entries"))
                self.assertEqual(len(entries),2)
                vault=self.base/"temporary-vault"
                vault.mkdir()
                for e in entries:
                    for _ in range(2):
                        path=sinks.obsidian(self.ks,vault,sinks.group_key(e),[e])
                    text=path.read_text(encoding="utf-8")
                    self.assertEqual(text.count("<!-- ks:"),1)
                    self.assertIn("【造物簿】", text)
                print("KnowledgeSync 2.5.1 isolated inbox -> Obsidian PASS")
            finally:
                db.close()

    def test_demo_isolated(self):
        desk=app.Desk(self.base/"testdesk")
        self.addCleanup(desk.real.close)
        self.addCleanup(desk.demo.close)
        self.assertTrue(desk.state()["demo"])
        self.assertEqual(len(desk.real.items()),0)
        with self.assertRaises(ValueError):desk.request(dict(op="sync",demo=True,opts={}))
        with self.assertRaises(ValueError):desk.validate([dict(path=str(self.docs),source="Codex",logs=False)]*2)

    def test_topic_grouping(self):
        def msg(uid,thread,title):
            return dict(type="message",role="assistant",id=uid,sessionId=thread,
                        content=[dict(type="output_text",text=title)])
        self.logs_write(msg("1","a","KnowledgeSync 离线同步方案"),msg("2","a","打包测试"),
                        msg("3","b","造物簿版本管理"),msg("4","b","实现第一版\n```py\npass\n```"))
        self.lib.scan()
        rows=knowledge.annotate(self.lib,self.lib.items())
        chats=[r for r in rows if r["thread"]]
        self.assertEqual(len(chats),4)
        self.assertEqual({r["area"] for r in chats},{"软件开发"})
        self.assertEqual({r["bucket"] for r in chats},{"对话"})
        self.assertEqual({(r["thread"],r["topic"]) for r in chats},{("a","KnowledgeSync"),("b","造物簿")})
        self.assertEqual(knowledge.detect("Knowledge Sync"),("软件开发","KnowledgeSync"))

    def test_classification_survives_scan(self):
        script=self.docs/"run.py"
        script.write_text("# 批量导出每月的选题清单\nprint(1)",encoding="utf8")
        self.lib.scan()
        def current():
            return next(r for r in knowledge.annotate(self.lib,self.lib.items()) if r["title"]==script.name)
        row=current()
        self.assertIn("选题清单",row["purpose"])
        self.assertEqual(row["path"],str(script))
        knowledge.move(self.lib,[row["id"]],"内容创作","月报")
        script.write_text("print(222)",encoding="utf8")
        self.lib.scan()
        self.assertEqual(current()["topic"],"月报")
        self.assertTrue(current()["manual"])
        knowledge.move(self.lib,[row["id"]],"","")
        self.assertFalse(current()["manual"])
        with self.assertRaises(ValueError):
            knowledge.move(self.lib,[row["id"]],"只有方向","")

    def test_device_preview(self):
        code="abcdef01"*4
        other=Library(self.base/"other")
        self.addCleanup(other.close)
        folder=self.base/"second"
        folder.mkdir()
        other_doc=folder/self.doc.name
        other_doc.write_bytes(self.doc.read_bytes())
        with other.db:
            other.put("roots",[dict(path=str(folder),source="本机文件",logs=False)])
        for lib in [other,self.lib]:
            lib.scan()
            self.assertEqual(knowledge.manifest(lib,code)["entries"],[])
            lib.mark(lib.items()[0]["id"],True,"不能泄露的备注")
        a=knowledge.manifest(self.lib,code)
        self.assertEqual(a,knowledge.manifest(other,code))
        self.assertNotEqual(a,knowledge.manifest(other,"abcd1234"*4))
        for val in [self.doc.name,code,str(folder),"不能泄露的备注","初始正文"]:
            self.assertNotIn(val,json.dumps(a,ensure_ascii=False))
        other_doc.write_text("第二份内容已经变化",encoding="utf8")
        other.scan()
        self.assertNotEqual(a,knowledge.manifest(other,code))
        self.assertEqual(a,knowledge.manifest(self.lib,code))
        with self.assertRaises(ValueError):knowledge.manifest(self.lib,"invalid")
        self.assertEqual(self.lib.db.execute("select count(*) from outbox").fetchone()[0],0)

    def revisit_rows(self):
        return knowledge.annotate(self.lib,self.lib.items())

    def turn(self,name,days,body,session="a",role="assistant"):
        return dict(type="message",role=role,id=name,sessionId=session,cwd=str(self.docs),
                    timestamp=(dt.datetime.now().astimezone()-dt.timedelta(days=days)).isoformat(),content=body)

    def test_open_clues(self):
        for text in ["还剩两张图没有核对","下次继续整理素材","下一步，试录十分钟",
                     "- [ ] 问采访对象时间", "## 下一步\n- 核对第一版", "TODO: check report",
                     "上一版已完成，但尚未确认标题","The next step is to check the spreadsheet"]:
            self.assertIsNotNone(revisit.signal(text),text)
        for text in ["旧版本已经完成","待办：整理清单。已全部完成。","- [x] 测试已完成",
                     "下一步已完成","如果你愿意，下一步可以再修改","没有未完成的任务","普通的天气问答",
                     "下次继续整理密码列表","待办：去 https://example.org 找图",
                     "> 下一步补齐内容","~~~\nTODO: rename\n~~~","下次再见"]:
            self.assertIsNone(revisit.signal(text),text)

    def test_revisit_conversation_gate(self):
        pending=self.turn("a1",32,"春天的旅行手账\n下一步，给花田的合照补上日期。")
        self.logs_write(pending,self.turn("b1",13,"下次继续录播客","b"),self.turn("c1",55,"普通的天气问答","c"))
        self.lib.scan()
        result=revisit.daily(self.lib,self.revisit_rows())
        self.assertEqual([r["age"] for r in result["cards"]],[32])
        card=result["cards"][0]
        self.assertTrue(all(w in pending["content"] for w in card["words"]))
        self.assertNotIn(str(self.docs),json.dumps(result,ensure_ascii=False))
        self.assertEqual(len(revisit.daily(self.lib,self.revisit_rows(),revisit.day()+dt.timedelta(days=1))["cards"]),2)
        self.logs_write(pending,self.turn("x",2,"私人的新问题",role="user"))
        self.lib.scan()
        self.assertEqual(revisit.daily(self.lib,self.revisit_rows())["cards"],[])
        self.assertNotIn("私人的新问题",str(list(self.lib.db.iterdump())))
        self.logs_write(pending,self.turn("a2",20,"全部完成"))
        self.lib.scan()
        self.assertEqual(revisit.daily(self.lib,self.revisit_rows())["cards"],[])
        self.logs_write(pending,self.turn("a2",20,"全部完成"),self.turn("a3",15,"下次继续整理第二册"))
        self.lib.scan()
        self.assertEqual(revisit.daily(self.lib,self.revisit_rows())["cards"][0]["age"],15)

    def test_revisit_linked_file(self):
        self.logs_write(self.turn("a1",32,"[初稿](自动化流程.md)\n下一步，完善图文排版"))
        self.lib.scan()
        self.assertEqual(revisit.daily(self.lib,self.revisit_rows())["cards"],[])

    def test_revisit_persistence_and_rotation(self):
        self.logs_write(*(self.turn(str(i),40+i,"周末访谈 "+str(i)+"\n待办：确认录音日期",str(i)) for i in range(7)))
        self.lib.scan()
        def feed(n=0):
            return revisit.daily(self.lib,self.revisit_rows(),revisit.day()+dt.timedelta(days=n))
        self.assertEqual(feed(),feed())
        self.assertEqual(len(feed()["cards"]),7)
        self.assertNotEqual(feed()["cards"][0]["id"],feed(1)["cards"][0]["id"])
        key=feed()["cards"][0]["key"]
        def act(mode):
            revisit.change(self.lib,self.revisit_rows(),dict(key=key,action=mode))
        act("tomorrow")
        self.assertEqual(len(feed()["cards"]),6)
        self.assertEqual(len(feed(1)["cards"]),7)
        act("week")
        self.assertEqual(len(feed(6)["held"]),1)
        self.assertEqual(len(feed(7)["held"]),0)
        act("done")
        again=Library(self.lib.root)
        self.addCleanup(again.close)
        self.assertEqual(revisit.daily(again,self.revisit_rows())["held"][0]["key"],key)
        self.assertEqual(len(feed(365)["held"]),1)
        act("restore")
        self.assertEqual(len(feed()["held"]),0)
        for count in (0,6,True):
            with self.assertRaises(ValueError):
                revisit.change(self.lib,[],dict(action="settings",prefs=dict(count=count,days=7,popup=True)))
        self.assertEqual(self.lib.db.execute("select count(*) from outbox").fetchone()[0],0)

    def test_revisit_synced_notes(self):
        stamp=(revisit.day()-dt.timedelta(days=45)).isoformat()
        text="春季访谈\n待办：和嘉宾核对最后两题"
        path=self.docs/"春季访谈.md"
        def archive(role,content):
            return ("<!-- knowledge-sync:"+"a"*16+" -->\n# 春季访谈\n\nWorkBuddy · "+stamp+
                    "\n\n<!-- ks:"+"b"*64+" -->\n## 13:50 · "+role+"\n\n> "+content.replace("\n","\n> ")+"\n")
        path.write_text(archive("助手",text),encoding="utf8")
        self.lib.scan()
        result=revisit.daily(self.lib,self.revisit_rows())
        self.assertEqual(len(result["cards"]),1)
        self.assertTrue(result["cards"][0]["archive"])
        self.logs_write(self.turn("a1",45,text))
        self.lib.scan()
        result=revisit.daily(self.lib,self.revisit_rows())
        self.assertEqual(len(result["cards"]),1)
        self.assertFalse(result["cards"][0]["archive"])
        path.write_text(archive("我","待办：我的个人提问"),encoding="utf8")
        self.lib.scan()
        self.assertEqual(len(revisit.daily(self.lib,self.revisit_rows())["cards"]),1)

    def test_wait_for_workbuddy(self):
        desk=app.Desk(self.base/"waitdesk")
        self.addCleanup(desk.real.close)
        self.addCleanup(desk.demo.close)
        with mock.patch.object(app,"HOME",self.base):
            root=self.base/".workbuddy/projects"
            roots=desk.validate([dict(path=str(root),source="WorkBuddy",logs=True)])
            self.assertTrue(roots[0]["wait"])
            with desk.real.db:desk.real.put("roots",roots)
            self.assertEqual(desk.real.scan()["failed"],0)
            self.assertIn(str(root),desk.state()["waiting"])
            root.mkdir(parents=True)
            (root/"sample.jsonl").write_text(json.dumps(dict(type="message",id="42",role="assistant",
                  timestamp=1782828714330,content=[dict(type="output_text",text="模板案例")])),encoding="utf8")
            self.assertEqual(desk.real.scan()["count"],1)
            self.assertEqual(desk.state()["waiting"],[])
            self.assertEqual(desk.real.items()[0]["source"],"WorkBuddy")
            with self.assertRaises(ValueError):desk.validate([dict(path=str(self.base/"other"),source="WorkBuddy",logs=True)])


if __name__=="__main__":
    unittest.main(verbosity=2)
