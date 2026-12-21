"""Synthetic single-book sandbox. Amounts are integer halalas."""
import json
import sqlite3
from pathlib import Path
from statistics import mean
from time import perf_counter

SCOPE = dict(company="demo", period="2026-03", currency="SAR", vendor="V1")
INV = dict(SCOPE, kind="invoice", id="I1", lines=[100000], vat=15000,
           total=115000, received=True, deductible=True)
PAY = dict(SCOPE, kind="payment", id="P1", amount=70000, ref="I1")


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


class Book:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS inbox(
          n INTEGER PRIMARY KEY, source TEXT, raw TEXT, state TEXT,
          stamp TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS events(
          key TEXT PRIMARY KEY, raw TEXT, state TEXT, reason TEXT);
        CREATE TABLE IF NOT EXISTS remote(
          key TEXT PRIMARY KEY, raw TEXT, entry TEXT);
        """)

    def row(self, sql, *args):
        return self.db.execute(sql, args).fetchone()

    def receive(self, doc, source, disconnect=False):
        raw = encode(doc)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            state = self.register(doc, raw)
            self.db.execute("INSERT INTO inbox(source,raw,state) VALUES(?,?,?)",
                            (source, raw, state))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        self.resume(disconnect)
        return state

    def register(self, d, raw):
        if not isinstance(d, dict) or any(d.get(k) != v for k,v in SCOPE.items()):
            return "wrong scope"
        kind = d.get("kind")
        if kind not in ("invoice","payment","link") or not valid(d.get("id")):
            return "unsupported"
        key = kind + ":" + d["id"]
        old = self.row("SELECT raw FROM events WHERE key=?", key)
        if old:
            return "duplicate" if raw == old[0] else "conflict"
        if kind == "invoice":
            lines = d.get("lines")
            if (not isinstance(lines,list) or not lines or not all(map(money, lines))
                    or not money(d.get("vat")) or not money(d.get("total"))
                    or sum(lines)+d["vat"] != d["total"]
                    or d.get("received") is not True or d.get("deductible") is not True):
                return "invalid invoice"
        elif kind == "payment":
            if not money(d.get("amount")) or (d.get("ref") is not None and not valid(d["ref"])):
                return "invalid payment"
        else:
            if not valid(d.get("ref")):
                return "invalid link"
            p = self.row("SELECT raw FROM events WHERE key=?", "payment:"+d["id"])
            if p and json.loads(p[0]).get("ref") not in (None,d["ref"]):
                return "conflict"
        self.db.execute("INSERT INTO events VALUES(?,?,?,?)",
                        (key,raw,"evidence" if kind=="link" else "pending",""))
        return "accepted"

    def resume(self, disconnect=False):
        # Local remote commits independently before the acknowledgement.
        for key, raw in self.db.execute("""SELECT key,raw FROM events
                WHERE state IN ('pending','unknown') ORDER BY key""").fetchall():
            d = json.loads(raw)
            if d["kind"] == "invoice":
                entry = dict(expense=sum(d["lines"]), input_vat=d["vat"], ap=-d["total"])
            else:
                link = self.row("SELECT raw FROM events WHERE key=?", "link:"+d["id"])
                ref = d.get("ref") or (json.loads(link[0])["ref"] if link else None)
                if not ref or (link and json.loads(link[0])["ref"] != ref):
                    self.mark(key,"pending","missing or conflicting reference")
                    continue
                inv = self.row("SELECT raw FROM events WHERE key=? AND state='verified'",
                               "invoice:"+ref)
                if not inv:
                    self.mark(key,"pending","missing invoice")
                    continue
                paid = sum(e["ap"] for k,e in self.entries().items()
                           if k != key and e.get("match")==ref)
                if paid+d["amount"] > json.loads(inv[0])["total"]:
                    self.mark(key,"pending","excess payment")
                    continue
                entry = dict(ap=d["amount"], bank=-d["amount"], match=ref)
            if sum(v for k,v in entry.items() if k!="match"):
                raise ValueError("unbalanced")
            expected = (raw, encode(entry))
            query = "SELECT raw,entry FROM remote WHERE key=?"
            if not self.row(query,key):
                self.mark(key,"unknown","awaiting receipt")
                self.db.execute("INSERT INTO remote VALUES(?,?,?)",(key,*expected))
                if disconnect:
                    raise ConnectionError(key)
            if self.row(query,key) != expected:
                self.mark(key,"disputed","readback mismatch")
            else:
                self.mark(key,"verified","")

    def mark(self,key,state,reason):
        self.db.execute("UPDATE events SET state=?,reason=? WHERE key=?",(state,reason,key))

    def entries(self):
        return {k:json.loads(e) for k,e in self.db.execute("SELECT key,entry FROM remote")}

    def report(self,budget,history):
        records = self.entries()
        balances = {a:sum(e.get(a,0) for e in records.values())
                    for a in ("expense","input_vat","ap","bank")}
        current = balances["expense"]
        plan = budget[SCOPE["period"]]
        issues = self.db.execute("SELECT key,state,reason FROM events WHERE state NOT IN ('verified','evidence')").fetchall()
        receipts = dict(self.db.execute("SELECT state,count(*) FROM inbox GROUP BY state"))
        return dict(entries=records, balances=balances, issues=issues, receipts=receipts,
                    provisional=bool(issues or receipts.keys()-{"accepted","duplicate"}),
                    variance=current-plan, percent=round((current-plan)*100/plan,2) if plan else None,
                    average=mean([history["2026-01"],history["2026-02"],current]))


def valid(x):
    return isinstance(x,str) and bool(x.strip())


def money(x):
    return type(x) is int and x>0


def demo(folder):
    start = perf_counter()
    root = Path(folder)
    data = Path(__file__).parent
    budget, history = [json.loads((data/name).read_text()) for name in ("budget.json","history.json")]
    book = Book(root/"demo.db")
    book.receive(INV,"ERP-A")
    book.receive(INV,"image:normalized")
    try:
        book.receive(PAY,"bank",True)
    except ConnectionError:
        book.db.close()
        book = Book(root/"demo.db")
    book.receive(PAY,"bank:retry")
    result = book.report(budget,history)
    book.db.close()
    out = root/"report.json"
    out.write_text(encode(result),encoding="utf8")
    if json.loads(out.read_text(encoding="utf8")) != json.loads(encode(result)):
        raise IOError("delivery")
    return result, perf_counter()-start


if __name__ == "__main__":
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as folder:
        print(json.dumps(demo(folder),indent=2))
