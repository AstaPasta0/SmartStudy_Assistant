import re
import time
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import List, Dict, Optional, Union
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from transformers import (
    AutoTokenizer,
    AutoProcessor,
    AutoModel,
    AutoModelForSequenceClassification,
    AutoModelForImageTextToText,
)
from core.config import (
    DEVICE,
    VISION_CHAT_MODEL,
    EMBEDDING_MODEL,
    RERANKER_MODEL,
    STAGE0_LORA_PATH,
    STAGE2_LORA_PATH,
    MAX_SLIDE_IMAGE_PX,
    VISION_MAX_TOKENS,
)

BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class PriorityGPULock:
    """
    Two-tier priority lock for the shared Qwen3-VL GPU model:
      - HIGH priority: Interactive Chat Q&A and Quiz/Flashcard generation.
      - LOW priority:  Background Stage 0 PDF Vision analysis.
    """

    def __init__(self):
        self._cond = threading.Condition()
        self._busy = False
        self._high_waiters = 0

    def has_high_priority_waiting(self) -> bool:
        with self._cond:
            return self._high_waiters > 0

    @contextmanager
    def acquire(self, high_priority: bool = False):
        with self._cond:
            if high_priority:
                self._high_waiters += 1
                try:
                    while self._busy:
                        self._cond.wait()
                    self._busy = True
                finally:
                    self._high_waiters -= 1
            else:
                while self._busy or self._high_waiters > 0:
                    self._cond.wait()
                self._busy = True
        try:
            yield
        finally:
            with self._cond:
                self._busy = False
                self._cond.notify_all()


class ModelManager:
    """Thread-safe lazy model loader with Priority GPU Scheduling & Batched Vision."""

    def __init__(self):
        self._lock = threading.Lock()
        self._gpu_lock = PriorityGPULock()
        self._emb_tok = None
        self._emb_model = None
        self._rr_tok = None
        self._rr_model = None
        self._qwen_proc = None
        self._qwen_model = None
        self._active_adapter = None

    def loaded_status(self) -> Dict[str, bool]:
        return {
            "embedder_loaded": self._emb_model is not None,
            "reranker_loaded": self._rr_model is not None,
            "qwen_loaded": self._qwen_model is not None,
        }

    def has_interactive_waiting(self) -> bool:
        return self._gpu_lock.has_high_priority_waiting()

    def clear_cuda_cache(self):
        if DEVICE == "cuda" and torch.cuda.is_available():
            torch.cuda.empty_cache()

    def _small_model_device(self) -> str:
        return "cuda" if DEVICE == "cuda" else ("mps" if DEVICE == "mps" else "cpu")

    def _load_embedder(self):
        if self._emb_model is None:
            with self._lock:
                if self._emb_model is None:
                    dev = self._small_model_device()
                    print(f"[Models] Loading embedder: {EMBEDDING_MODEL} on {dev.upper()} ...")
                    self._emb_tok = AutoTokenizer.from_pretrained(EMBEDDING_MODEL, token=False)
                    model = AutoModel.from_pretrained(EMBEDDING_MODEL, token=False)
                    if dev != "cpu":
                        model = model.to(dev)
                    model.eval()
                    self._emb_model = model
                    print(f"[Models] Embedder ready on {dev.upper()}.")

    def embed_texts(self, texts: List[str], batch_size: int = 32, is_query: bool = False) -> np.ndarray:
        self._load_embedder()
        if not texts:
            return np.zeros((0, 384), dtype="float32")
        dev = next(self._emb_model.parameters()).device
        use_bge = "bge" in EMBEDDING_MODEL.lower()
        prepared = [f"{BGE_QUERY_PREFIX}{t}" for t in texts] if (use_bge and is_query) else texts
        all_vecs = []
        for i in range(0, len(prepared), batch_size):
            batch = prepared[i : i + batch_size]
            enc = self._emb_tok(
                batch, padding=True, truncation=True, max_length=512, return_tensors="pt"
            )
            enc = {k: v.to(dev) for k, v in enc.items()}
            with torch.inference_mode():
                out = self._emb_model(**enc)
            if use_bge:
                pooled = out.last_hidden_state[:, 0]
            else:
                mask = enc["attention_mask"].unsqueeze(-1).expand(out.last_hidden_state.size()).float()
                pooled = torch.sum(out.last_hidden_state * mask, 1) / torch.clamp(mask.sum(1), min=1e-9)
            normed = F.normalize(pooled, p=2, dim=1).detach().cpu().numpy().astype("float32")
            all_vecs.append(normed)
        return np.vstack(all_vecs)

    def _load_reranker(self):
        if self._rr_model is None:
            with self._lock:
                if self._rr_model is None:
                    dev = self._small_model_device()
                    print(f"[Models] Loading reranker: {RERANKER_MODEL} on {dev.upper()} ...")
                    self._rr_tok = AutoTokenizer.from_pretrained(RERANKER_MODEL, token=False)
                    model = AutoModelForSequenceClassification.from_pretrained(
                        RERANKER_MODEL, token=False
                    )
                    if dev != "cpu":
                        model = model.to(dev)
                    model.eval()
                    self._rr_model = model
                    print(f"[Models] Reranker ready on {dev.upper()}.")

    def rerank(self, query: str, docs: List[str]) -> List[float]:
        self._load_reranker()
        if not docs:
            return []
        dev = next(self._rr_model.parameters()).device
        pairs = [(query, d) for d in docs]
        enc = self._rr_tok(
            pairs, padding=True, truncation=True, max_length=512, return_tensors="pt"
        )
        enc = {k: v.to(dev) for k, v in enc.items()}
        with torch.inference_mode():
            logits = self._rr_model(**enc).logits.squeeze(-1)
        if logits.ndim == 0:
            logits = logits.unsqueeze(0)
        return torch.sigmoid(logits).detach().cpu().numpy().astype(float).tolist()

    def _select_dtype(self):
        if DEVICE == "cuda":
            if torch.cuda.is_bf16_supported():
                return torch.bfloat16
            return torch.float16
        if DEVICE == "mps":
            return torch.float16
        return torch.float32

    def _load_qwen(self):
        if self._qwen_model is None:
            with self._lock:
                if self._qwen_model is None:
                    target_dtype = self._select_dtype()
                    print(f"[Models] Loading {VISION_CHAT_MODEL} on {DEVICE.upper()} ({target_dtype}) ...")
                    proc = AutoProcessor.from_pretrained(VISION_CHAT_MODEL, token=False)
                    if hasattr(proc, "tokenizer") and proc.tokenizer is not None:
                        proc.tokenizer.padding_side = "left"
                    max_px = MAX_SLIDE_IMAGE_PX * MAX_SLIDE_IMAGE_PX
                    img_proc = getattr(proc, "image_processor", None)
                    if img_proc is not None and isinstance(getattr(img_proc, "size", None), dict):
                        img_proc.size = {"shortest_edge": 128 * 128, "longest_edge": max_px}
                    self._qwen_proc = proc

                    kwargs = {"token": False, "attn_implementation": "sdpa"}
                    if DEVICE == "cuda":
                        kwargs["device_map"] = "cuda:0"

                    try:
                        model = AutoModelForImageTextToText.from_pretrained(
                            VISION_CHAT_MODEL, dtype=target_dtype, **kwargs
                        )
                    except TypeError:
                        model = AutoModelForImageTextToText.from_pretrained(
                            VISION_CHAT_MODEL, torch_dtype=target_dtype, **kwargs
                        )

                    if DEVICE == "mps":
                        model = model.to("mps")
                    model.eval()
                    self._qwen_model = model
                    self._try_attach_adapters()
                    print(f"[Models] {VISION_CHAT_MODEL} ready on {model.device}.")

    def _try_attach_adapters(self):
        adapters = []
        for name, path in (("stage0", Path(STAGE0_LORA_PATH)), ("stage2", Path(STAGE2_LORA_PATH))):
            if (path / "adapter_config.json").exists():
                adapters.append((name, path))
        if not adapters:
            return
        try:
            from peft import PeftModel
            first_name, first_path = adapters[0]
            self._qwen_model = PeftModel.from_pretrained(
                self._qwen_model, str(first_path), adapter_name=first_name
            )
            for name, path in adapters[1:]:
                self._qwen_model.load_adapter(str(path), adapter_name=name)
            self._active_adapter = first_name
            print(f"[Models] Attached LoRA adapters: {[a[0] for a in adapters]}")
        except Exception as exc:
            print(f"[Models] Skipping LoRA attachment ({exc}); using base weights.")

    def _select_adapter(self, adapter_name: Optional[str]):
        if self._qwen_model is None or not hasattr(self._qwen_model, "set_adapter"):
            return
        try:
            if adapter_name and adapter_name in getattr(self._qwen_model, "peft_config", {}):
                self._qwen_model.enable_adapter_layers()
                self._qwen_model.set_adapter(adapter_name)
                self._active_adapter = adapter_name
            else:
                self._qwen_model.disable_adapter_layers()
                self._active_adapter = None
        except Exception:
            pass

    @staticmethod
    def _clean_output(text: str) -> str:
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
        return text.strip()

    def _run_generate(
        self,
        messages,
        max_new_tokens: int,
        adapter_name: Optional[str],
        high_priority: bool,
    ) -> str:
        with self._gpu_lock.acquire(high_priority=high_priority):
            self._select_adapter(adapter_name)
            t0 = time.time()
            inputs = self._qwen_proc.apply_chat_template(
                messages,
                tokenize=True,
                add_generation_prompt=True,
                return_dict=True,
                return_tensors="pt",
            )
            inputs = {k: v.to(self._qwen_model.device) for k, v in inputs.items() if hasattr(v, "to")}
            with torch.inference_mode():
                gen_ids = self._qwen_model.generate(
                    **inputs,
                    max_new_tokens=max_new_tokens,
                    do_sample=False,
                    use_cache=True,
                )
            trimmed = [o[len(i) :] for i, o in zip(inputs["input_ids"], gen_ids)]
            n_tokens = len(trimmed[0]) if trimmed else 0
            elapsed = max(time.time() - t0, 1e-4)
            out = self._qwen_proc.batch_decode(
                trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
            )[0]
            tag = "HIGH" if high_priority else "BG"
            print(f"    [Qwen3-VL:{tag}] {n_tokens} tok in {elapsed:.2f}s ({n_tokens / elapsed:.1f} tok/s)")
            return self._clean_output(out)

    def generate_vision(
        self, pil_img: Image.Image, prompt: str, max_new_tokens: int = VISION_MAX_TOKENS
    ) -> str:
        self._load_qwen()
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": pil_img},
                    {"type": "text", "text": prompt},
                ],
            }
        ]
        return self._run_generate(
            messages,
            max_new_tokens=max_new_tokens,
            adapter_name="stage0",
            high_priority=False,
        )

    def generate_vision_batch(
        self,
        pil_images: List[Image.Image],
        prompts: Union[str, List[str]],
        max_new_tokens: int = VISION_MAX_TOKENS,
    ) -> List[str]:
        """
        Batches multiple visual slides in ONE GPU call (cleanly via tokenize=False + processor call,
        zero Transformers 5.x processor_kwargs warnings).
        """
        if not pil_images:
            return []
        prompt_list = [prompts] * len(pil_images) if isinstance(prompts, str) else list(prompts)
        if len(pil_images) == 1:
            return [self.generate_vision(pil_images[0], prompt_list[0], max_new_tokens=max_new_tokens)]

        self._load_qwen()
        try:
            with self._gpu_lock.acquire(high_priority=False):
                self._select_adapter("stage0")
                if hasattr(self._qwen_proc, "tokenizer") and self._qwen_proc.tokenizer is not None:
                    self._qwen_proc.tokenizer.padding_side = "left"

                t0 = time.time()
                rendered_texts = []
                for pr in prompt_list:
                    msg = [
                        {
                            "role": "user",
                            "content": [
                                {"type": "image"},
                                {"type": "text", "text": pr},
                            ],
                        }
                    ]
                    rendered_texts.append(
                        self._qwen_proc.apply_chat_template(
                            msg, tokenize=False, add_generation_prompt=True
                        )
                    )

                inputs = self._qwen_proc(
                    text=rendered_texts,
                    images=pil_images,
                    padding=True,
                    return_tensors="pt",
                )
                inputs = {k: v.to(self._qwen_model.device) for k, v in inputs.items() if hasattr(v, "to")}
                with torch.inference_mode():
                    gen_ids = self._qwen_model.generate(
                        **inputs,
                        max_new_tokens=max_new_tokens,
                        do_sample=False,
                        use_cache=True,
                    )
                trimmed = [o[len(i) :] for i, o in zip(inputs["input_ids"], gen_ids)]
                decoded = self._qwen_proc.batch_decode(
                    trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
                )
                total_toks = sum(len(t) for t in trimmed)
                elapsed = max(time.time() - t0, 1e-4)
                print(
                    f"    [Qwen3-VL:BATCHx{len(pil_images)}] {total_toks} total tok in {elapsed:.2f}s "
                    f"({total_toks / elapsed:.1f} agg tok/s | {elapsed / len(pil_images):.2f}s/slide)"
                )
                return [self._clean_output(x) for x in decoded]
        except Exception as exc:
            print(f"    [Qwen3-VL] Batched vision fallback to single-page ({exc})")
            return [
                self.generate_vision(img, pr, max_new_tokens=max_new_tokens)
                for img, pr in zip(pil_images, prompt_list)
            ]

    def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        max_new_tokens: int = 512,
        adapter_name: Optional[str] = None,
    ) -> str:
        """Interactive HIGH-priority text generation (Chat Q&A & Stage 2 Quiz/Flashcards)."""
        self._load_qwen()
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": [{"type": "text", "text": system_prompt}]})
        if history:
            for turn in history[-4:]:
                messages.append({
                    "role": turn["role"],
                    "content": [{"type": "text", "text": turn["content"]}],
                })
        messages.append({"role": "user", "content": [{"type": "text", "text": prompt}]})
        return self._run_generate(
            messages,
            max_new_tokens=max_new_tokens,
            adapter_name=adapter_name,
            high_priority=True,
        )


models = ModelManager()
