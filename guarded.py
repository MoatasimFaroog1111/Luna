"""Evaluate a second, template-based check. No live ledger writes."""
import json
import re
from decimal import Decimal
from finance_ai import LABELS

# Keep integer halalas within the browser's exact numeric range.
VALUE = r'([0-9]{1,13}\.[0-9]{2})'


def parse_document(text):
    for invoice,payment,total,reference in LABELS:
        m = re.fullmatch(fr'{invoice} (I[0-9]+) \| {VALUE} \+ {VALUE} \| {total} SAR {VALUE}',text)
        if m:
            identifier,net,tax,gross = m.groups()
            if Decimal(net)+Decimal(tax) != Decimal(gross):
                return None
            return dict(kind='invoice',id=identifier,amount=int(Decimal(gross)*100),ref=None)
        m = re.fullmatch(fr'{payment} (P[0-9]+) SAR {VALUE}(?: {reference} (I[0-9]+))?',text)
        if m:
            identifier,amount,ref = m.groups()
            return dict(kind='payment',id=identifier,amount=int(Decimal(amount)*100),ref=ref)
    return None


def unpack(raw):
    raw = raw.strip()
    if raw.startswith('```json') and raw.endswith('```'):
        raw = raw[7:-3].strip()
    try:
        data = json.loads(raw,parse_float=Decimal)
    except ValueError:
        return {}
    return data if isinstance(data,dict) else {}


def checked(text,raw):
    # This template supplies the authoritative amount and invoice reference.
    known = parse_document(text)
    proposal = unpack(raw)
    if not known or not known['amount']:
        return None
    if any(known[k]!=proposal.get(k) for k in ('kind','id')):
        return None
    if known['kind']=='payment' and (not known['ref'] or proposal.get('ref')!=known['ref']):
        return None
    value = proposal.get('amount')
    if type(value) is Decimal and value.is_finite() and value.as_tuple().exponent in (-1,-2):
        value *= 100
    elif type(value) is not int:
        return None
    return known if value == known['amount'] else None


if __name__ == '__main__':
    import sys
    from pathlib import Path
    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    for lang in ('AR','EN','FR','all'):
        rows = [r for r in data if lang in (r['lang'],'all')]
        print(lang,len(rows),'strict',sum(r['exact'] for r in rows),
              'unwrapped fields', {k:sum(unpack(r['raw']).get(k,False)==r['target'][k]
                                      for r in rows) for k in rows[0]['target']},
              'templates', sum(parse_document(r['document'])==r['target'] for r in rows))
        approved = [(r,checked(r['document'],r['raw'])) for r in rows]
        print('matched',sum(x==r['target'] for r,x in approved),
              'wrong',sum(x is not None and x!=r['target'] for r,x in approved),
              'held',sum(x is None for r,x in approved))
