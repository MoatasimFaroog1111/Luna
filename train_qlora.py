"""Run only on a CUDA training machine with synthetic data."""
import json
from pathlib import Path
from finance_ai import prompt
import torch
from transformers import (AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig,
                          Trainer, TrainingArguments, DataCollatorForSeq2Seq)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

if not torch.cuda.is_available():
    raise SystemExit("CUDA required")
name = "Qwen/Qwen2.5-1.5B-Instruct"
tokenizer = AutoTokenizer.from_pretrained(name)
model = AutoModelForCausalLM.from_pretrained(name,device_map={"":0},
    quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type="nf4",
                                         bnb_4bit_compute_dtype=torch.float16))
model.config.use_cache = False
model = get_peft_model(prepare_model_for_kbit_training(model),
    LoraConfig(task_type="CAUSAL_LM",r=8,lora_alpha=16,lora_dropout=.05,
               target_modules=["q_proj","v_proj"]))


def dataset(split):
    rows = []
    for line in Path(f"synthetic/{split}.jsonl").read_text(encoding="utf8").splitlines():
        row = json.loads(line)
        prefix = tokenizer.encode(prompt(row["document"]),add_special_tokens=False)
        answer = tokenizer.encode(json.dumps(row["target"]),add_special_tokens=False)+[tokenizer.eos_token_id]
        rows.append(dict(input_ids=prefix+answer,labels=[-100]*len(prefix)+answer))
    return rows


trainer = Trainer(model=model,train_dataset=dataset("train"),eval_dataset=dataset("validation"),
    data_collator=DataCollatorForSeq2Seq(tokenizer),
    args=TrainingArguments(output_dir="runs",per_device_train_batch_size=1,
        per_device_eval_batch_size=1,gradient_accumulation_steps=16,learning_rate=1e-4,
        fp16=True,num_train_epochs=2,eval_strategy="epoch",save_strategy="epoch",
        load_best_model_at_end=True,report_to="none",seed=42))
trainer.train()
trainer.save_model("adapter")
tokenizer.save_pretrained("adapter")
