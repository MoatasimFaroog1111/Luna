"""CPU evaluation of the pinned Qwen GGUF on synthetic held-out prompts."""
import hashlib
import json
import statistics
import sys
import time
from pathlib import Path

from finance_ai import prompt, samples

SHA = '6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'


def measure(path, output):
    from llama_cpp import Llama
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != SHA:
            raise ValueError('Unexpected model checksum')
    model = Llama(model_path=str(path), n_ctx=1024, n_threads=4, verbose=False)
    results = []
    cases = [row for split, row in samples() if split == 'test']
    for i, row in enumerate(cases):
        start = time.perf_counter()
        raw = model(prompt(row['document']), max_tokens=96, temperature=0,
                    stop=['<|im_end|>'])['choices'][0]['text']
        elapsed = time.perf_counter() - start
        try:
            pred = json.loads(raw)
        except ValueError:
            pred = None
        target = row['target']
        fields = {k: isinstance(pred,dict) and k in pred and type(pred[k]) is type(v)
                  and pred[k] == v for k,v in target.items()}
        results.append(dict(lang=('AR','EN','FR')[i//2%3], **row, raw=raw,
                            exact=all(fields.values()) and pred == target,
                            fields=fields, seconds=elapsed))
        if len(results)%6 == 0:
            output.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
            print(len(results),sum(r['exact'] for r in results),round(elapsed,2),flush=True)
    times = sorted(r['seconds'] for r in results)
    print('median, p95',statistics.median(times),times[170])


if __name__ == '__main__':
    measure(Path(sys.argv[1]),Path(sys.argv[2]))
    if sys.platform.startswith("linux"):
        import resource
        print("peak RSS KiB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
