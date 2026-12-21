"""Offline synthetic extraction demo with template verification."""
from pathlib import Path
import hashlib,json,sys
from finance_ai import prompt
from guarded import checked

def load(path):
    from llama_cpp import Llama
    checksum = Path(__file__).with_name("SHA256.txt").read_text().split()[0]
    with open(path,"rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=checksum:
            raise SystemExit("Model checksum mismatch")
    return Llama(model_path=str(path),n_ctx=512,n_threads=4,n_batch=64,verbose=False)

def extract(model,text):
    if len(model.tokenize(prompt(text).encode()))>440:
        raise ValueError("Document too long")
    raw=model(prompt(text),temperature=0,max_tokens=64,stop=['<|im_end|>'])['choices'][0]['text']
    return dict(raw=raw,verified_template=checked(text,raw))

if __name__=='__main__':
    model=load(Path(sys.argv[1]) if len(sys.argv)>1 else Path('Athmar-Q4_K_M.gguf'))
    while text:=input("Document > ").strip():
        print(json.dumps(extract(model,text),ensure_ascii=False))
