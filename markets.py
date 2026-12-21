"""Generate initial research inventory, without claiming vendor support."""
import csv
from pathlib import Path

groups = """SA AE KW QA BH OM|Qoyod,Wafeq,Daftra,Zoho Books,TallyPrime
GB IE|FreeAgent,Xero,Sage 50
DE AT CH|DATEV,Lexware,BMD,Abacus
FR MC LU BE|Pennylane,Cegid,Sage 100,WinBooks
NL BE|Exact Online
DK NO SE FI IS|Visma,Fortnox,e-conomic,Procountor
ES AD PT|Holded,PRIMAVERA
IT SM VA MT|Zucchetti,TeamSystem
PL CZ SK|Comarch ERP,POHODA
EE LV LT|Merit Aktiva,Horizon,Rivile
RO MD BG HU|SAGA,Microinvest,Számlázz.hu
HR SI RS BA ME MK XK AL|PANTHEON,Minimax
GR CY|SoftOne
UA|BAS
RU BY AM AZ GE KZ|1C
TR|Logo
LI|Abacus
US|QuickBooks Online,QuickBooks Desktop Pro,QuickBooks Desktop Premier,QuickBooks Desktop Enterprise,Sage Intacct,Sage 50 US,Acumatica,Xero,Zoho Books
AU|MYOB Business,MYOB AccountRight,Reckon One,Xero,QuickBooks Online AU
CA|QuickBooks Online CA,Sage 50 CA,Sage Intacct,FreshBooks,Wave,Xero,Acomba,Sage 300,Avantage"""
common = "SAP S/4HANA,SAP Business One,Oracle Fusion Cloud Financials,Oracle NetSuite,Dynamics 365 Finance,Dynamics 365 Business Central,Odoo".split(",")
countries = {}
for line in groups.splitlines():
    codes,products = line.split("|")
    for code in codes.split():
        countries.setdefault(code,set(common)).update(products.split(","))
ops = "read draft post attach pay reconcile correct reports verify".split()
with Path("coverage.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w = csv.writer(f)
    w.writerow(["market","product","version","plan","hosting","method","rights","cost","limits","official_docs","checked","last_test","adoption","source","source_date"]+ops)
    for code,products in sorted(countries.items()):
        for p in sorted(products):
            w.writerow([code,p,"18" if p=="Odoo" else "","Enterprise" if p=="Odoo" else ""]+[""]*11+["غير متحقق منها"]*9)
print(len(countries),sum(map(len,countries.values())))
