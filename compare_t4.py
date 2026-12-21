import json
import time
from pathlib import Path
from finance_ai import prompt


def score(rows):
    if not rows:
        raise ValueError("Empty evaluation")
    fields = ("kind","id","ref","amount")
    counts = dict.fromkeys(fields,0)
    exact = 0
    for row in rows:
        try:
            pred = json.loads(row["raw"])
        except ValueError:
            pred = None
        target = row["target"]
        if not isinstance(pred,dict):
            continue
        correct = {k: k in pred and type(pred[k]) is type(target[k]) and pred[k]==target[k]
                   for k in fields}
        for k in fields:
            counts[k] += correct[k]
        exact += all(correct.values()) and pred.keys()==target.keys()
    return dict(total=len(rows),exact=exact,fields=counts)


def evaluate(model,tokenizer,phase):
    import torch
    model.eval()
    rows = [json.loads(line) for line in Path("synthetic/test.jsonl").read_text().splitlines()]
    assert len(rows)==180
    tokenizer.padding_side = "left"
    torch.cuda.synchronize()
    start = time.monotonic()
    with torch.inference_mode():
        for i in range(0,len(rows),8):
            batch = rows[i:i+8]
            x = tokenizer([prompt(r["document"]) for r in batch],padding=True,
                          add_special_tokens=False,return_tensors="pt").to("cuda")
            out = model.generate(**x,max_new_tokens=96,do_sample=False,use_cache=True,
                                 pad_token_id=tokenizer.pad_token_id)
            texts = tokenizer.batch_decode(out[:,x.input_ids.size(1):],skip_special_tokens=True)
            for r,raw in zip(batch,texts,strict=True):
                r["raw"] = raw
                r["language"] = {"فاتورة":"AR","سداد":"AR","Invoice":"EN","Payment":"EN",
                                 "Facture":"FR","Paiement":"FR"}[r["document"].split()[0]]
            print(phase,i+len(batch),flush=True)
    tokenizer.padding_side = "right"
    report = dict(seconds=time.monotonic()-start,all=score(rows))
    for lang in ("AR","EN","FR"):
        report[lang]=score([r for r in rows if r["language"]==lang])
    Path(f"adapter/{phase}.json").write_text(json.dumps(rows,ensure_ascii=False))
    print(phase,report,flush=True)
    return report
