"""Regenerate the synthetic data, exception queue, and static dashboard."""
import csv
import json
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AS_OF = date(2026, 11, 30)
ORIGIN = date(2026, 11, 1)
RULES = {0:"Missing bank credit", 1:"Amount mismatch", 2:"Duplicate bank reference",
         3:"Currency mismatch", 4:"Late settlement"}
CURRENCIES = ("USD", "CAD", "EUR", "GBP")
PARTNERS = ("Atlas Bank", "Harbor Trust", "Meridian Bank")
SCHEMA = """
CREATE TABLE ledger(ref TEXT PRIMARY KEY, value_date TEXT NOT NULL, partner TEXT NOT NULL,
                    currency TEXT NOT NULL, amount_minor INTEGER NOT NULL CHECK(amount_minor>0));
CREATE TABLE bank(entry_id TEXT PRIMARY KEY, ref TEXT NOT NULL, posted_date TEXT NOT NULL,
                  currency TEXT NOT NULL, amount_minor INTEGER NOT NULL CHECK(amount_minor>0));
CREATE INDEX bank_ref ON bank(ref);
"""

def csv_file(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

def generate():
    rand = random.Random(73)
    ledger, bank, expected = [], [], {}
    def credit(ref, posted, currency, minor):
        assert posted <= AS_OF
        bank.append((f"B{len(bank)+1:05d}", ref, posted.isoformat(), currency, minor))
    for i in range(2400):
        ref=f"PAY-{i+1:05d}"
        planned=ORIGIN+timedelta(days=i%27)
        pattern=i%59
        target=RULES.get(pattern,"Matched")
        if pattern==5:
            planned=AS_OF-timedelta(days=i%2)
            target="Pending"
        currency=rand.choice(CURRENCIES)
        cents=rand.randint(15000,3500000)
        ledger.append((ref,planned.isoformat(),rand.choice(PARTNERS),currency,cents))
        expected[ref]=target
        if target in ("Pending","Missing bank credit"):
            continue
        posted=planned+timedelta(days=3 if pattern==4 else rand.randrange(3))
        bank_currency=CURRENCIES[(CURRENCIES.index(currency)+1)%len(CURRENCIES)] if pattern==3 else currency
        credit(ref,posted,bank_currency,cents-(2500 if pattern==1 else 0))
        if pattern==2:
            credit(ref,posted,currency,cents)
    for i in range(12):
        ref=f"ORPHAN-{i+1:03d}"
        credit(ref,AS_OF,rand.choice(CURRENCIES),rand.randint(15000,200000))
        expected[ref]="Unmatched bank credit"
    return ledger, bank, expected

def reconcile(ledger, bank):
    with sqlite3.connect(":memory:") as con:
        con.row_factory=sqlite3.Row
        con.executescript(SCHEMA)
        con.executemany("INSERT INTO ledger VALUES(?,?,?,?,?)",ledger)
        con.executemany("INSERT INTO bank VALUES(?,?,?,?,?)",bank)
        q=(ROOT/"sql/reconcile.sql").read_text()
        return [dict(row) for row in con.execute(q,{"as_of":AS_OF.isoformat()})]

def main():
    ledger, bank, _=generate()
    rows=reconcile(ledger,bank)
    csv_file(ROOT/"data/ledger.csv",("ref","value_date","partner","currency","amount_minor"),ledger)
    csv_file(ROOT/"data/bank.csv",("entry_id","ref","posted_date","currency","amount_minor"),bank)
    breaks=[row for row in rows if row["status"] not in ("Matched","Pending")]
    csv_file(ROOT/"outputs/exceptions.csv",list(rows[0]),[row.values() for row in breaks])
    template=(ROOT/"dashboard.template.html").read_text(encoding="utf-8")
    data=json.dumps(rows,separators=(",",":")).replace("<","\\u003c")
    (ROOT/"index.html").write_text(template.replace("__DATA__",data),encoding="utf-8")
    print(f"{len(ledger):,} ledger payments, {len(bank):,} statement rows, {len(breaks):,} exceptions")

if __name__=="__main__":
    main()
