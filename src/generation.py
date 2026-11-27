"""Batched HF generation (vLLM is not available on native Windows)."""
import torch
from tqdm import tqdm
from transformers import AutoModelForCausalLM, AutoTokenizer


def load_model(path: str):
    tok = AutoTokenizer.from_pretrained(path, padding_side="left")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.bfloat16, device_map="cuda")
    model.eval()
    return model, tok


@torch.inference_mode()
def generate(model, tok, conversations, n=1, temperature=0.0, max_new_tokens=512, batch_size=128, desc="gen",
             stop_strings=None, repetition_penalty=1.0):
    """Return a list (len = len(conversations)) of lists of n completions.
    A conversation is a list of chat messages (chat template applied) or a plain string (used as is).
    repetition_penalty is always passed explicitly, so every checkpoint is decoded identically whatever its
    generation_config.json says. Default 1.0 (off): Qwen's chat default of 1.1, which Part A inherited, lowers the
    score of numbers already written and cost about 9 points on GSM8K validation for both base and SFT models."""
    texts = [c if isinstance(c, str) else tok.apply_chat_template(c, tokenize=False, add_generation_prompt=True)
             for c in conversations]
    order = sorted(range(len(texts)), key=lambda i: -len(texts[i]))  # length-sorted batching
    out = [None] * len(texts)
    per_batch = max(1, batch_size // n)
    for s in tqdm(range(0, len(order), per_batch), desc=desc):
        idx = order[s : s + per_batch]
        enc = tok([texts[i] for i in idx], return_tensors="pt", padding=True).to(model.device)
        kwargs = dict(max_new_tokens=max_new_tokens, pad_token_id=tok.pad_token_id, num_return_sequences=n,
                      repetition_penalty=repetition_penalty)
        if stop_strings:
            kwargs.update(stop_strings=stop_strings, tokenizer=tok)
        if temperature > 0:
            kwargs.update(do_sample=True, temperature=temperature, top_p=1.0, top_k=0)
        else:
            kwargs.update(do_sample=False, temperature=None, top_p=None, top_k=None)
        gen = model.generate(**enc, **kwargs)
        dec = tok.batch_decode(gen[:, enc["input_ids"].shape[1] :], skip_special_tokens=True)
        for j, i in enumerate(idx):
            out[i] = dec[j * n : (j + 1) * n]
    return out
