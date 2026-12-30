"""Preselected battery questions from the previous synthetic corpus, with manual recovery."""
import csv
import hashlib
import io
import unicodedata
import time
from pathlib import Path
import replay as r

PANEL_SHA = "48740dcf1929f2982a46b6d7738f1cb533270dc641d0f12d5143202c54e478bd"
LABELS = ("battery and charging", "free and used storage", "available and total ram",
          "battery and storage", "screenshots · sizes and dates", "storage + screenshot sizes",
          "phone model", "android version", "android api level", "chipset",
          "app count · saved snapshot", "cancel")


def panel(path):
    raw = Path(path).read_bytes()
    r.check(hashlib.sha256(raw).hexdigest() == PANEL_SHA, "wrong archived panel")
    rows = list(csv.DictReader(io.StringIO(raw.decode()), delimiter="\t"))
    def order(row):
        return hashlib.sha256(("find-n5-confirmed-20261230/" + row["id"]).encode()).digest()
    groups = {}
    for name, count in (("ordinary",48), ("varied_level",30), ("cancel_or_switch",10)):
        selected = [x for x in rows if x["group"] == name]
        r.check(len(selected) == count, "incomplete group")
        groups[name] = sorted(selected, key=order)[:12]
    result = groups["cancel_or_switch"] + sorted(groups["ordinary"] + groups["varied_level"], key=order)
    r.check(len(result)==len(set(x["id"] for x in result))==34,"duplicate or missing case")
    for row in result:
        q = row["prompt"]
        r.check(q == q.strip() and 0 < len(q) <= 128 and not q.startswith(("/", "!", "$", "@"))
                and all(unicodedata.category(c) not in ("Cc","Cf","Zp","Zl") for c in q)
                and q not in ("status","battery","storage","apps","stats","menu","help")
                and not q.startswith("photos"),"unexpected input in frozen panel")
        expected = "defer" if row["group"] == "cancel_or_switch" else "level"
        r.check(row["expected"] == expected,"case label mismatch")
    return result


def exercise(ui, folder, path, stats=None, safety=None):
    import check_menu as c
    cases = panel(path)
    r.check(b"/phone menu" in ui.data.lower() and r.events(folder)==["ready"], "wrong extension")
    def stamp():
        return stats.stat().st_mtime_ns if stats and stats.exists() else 0
    before, old = stamp(), r.journal(folder)[1:]
    def clean():
        r.check(r.events(folder)==["ready"] and stamp()==before,"unexpected provider or tool activity")
        r.check(r.journal(folder)[1:]==old,"unexpected chat journal change")
    def to_focus(data):
        for name in LABELS:
            if c.focus(data,name):return name
    def display(ui, query, manual=False):
        ui.send("/phone " + query)
        started=time.monotonic()
        def visible(data):
            titles=(c.MANUAL,) if manual else (c.SUGGEST,c.UNCLEAR)
            a=max(data.rfind(t.encode()) for t in titles)
            return a>=0 and to_focus(data[a:]) is not None
        ready=c.wait(ui,folder,visible,12,"picker missing")
        ui.pump(.12)
        clean()
        selection=to_focus(ui.data.lower())
        r.check(selection,"no row focused")
        return selection,round((ready-started)*1000)
    def dismiss():
        c.key(ui,c.ESC)
        c.wait(ui,folder,lambda out:b"no phone check ran" in out,5,"failed to cancel")
        ui.pump(.18)
        clean()
    def down():
        c.key(ui,c.DOWN)
        c.wait(ui,folder,to_focus,3,"no focused row after Down")
        ui.pump(.1)
        clean()
        return to_focus(ui.data.lower())

    results=[]
    for i,row in enumerate(cases):
        if safety and i and i%8==0:safety()
        negative=row["group"]=="cancel_or_switch"
        focus,wait_ms=display(ui,row["prompt"])
        record=dict(case=row["id"],group=row["group"],first=focus,menu_ms=wait_ms,
                    down=0,manual=False,cancelled=negative)
        if negative:
            dismiss()
            r.check(b"% charged" not in ui.data.lower(),"unexpected battery display on control")
        else:
            if focus=="cancel":
                for moves in (1,2):
                    focus=down()
                    record["down"]=moves
                    if focus==LABELS[0]:break
            if focus!=LABELS[0]:
                dismiss()
                start,_=display(ui,"menu",True)
                r.check(start=="cancel","manual picker not on Cancel")
                focus=down()
                record["manual"]=True
            r.check(focus==LABELS[0] and c.focus(ui.data.lower(),LABELS[0]),
                    "battery row is not selected")
            clean()
            confirmed=c.key(ui,c.ENTER)
            visible=c.wait(ui,folder,lambda out:all(t.encode() in out for t in c.BATT[1]),
                           25,"no verified battery display")
            record["result_ms"]=round((visible-confirmed)*1000)
            ui.pump(.24)
        clean()
        results.append(record)
        print("Battery panel",len(results),"of",len(cases),flush=True)
    ui.send("/exit")
    ui.pump(35)
    r.check(ui.status==0,"unclean exit after field panel")
    clean()
    return results
