import re
import json
import random
from typing import List, Dict
import numpy as np
from core.model_manager import models


def _parse_json_array(raw: str) -> List[Dict]:
    cleaned = re.sub(r"```(?:json)?", "", raw).strip()

    # 1. Try full JSON array parse (with trailing-comma cleanup)
    match = re.search(r"\[.*\]", cleaned, re.DOTALL)
    if match:
        candidate = match.group(0)
        for text_try in (
            candidate,
            re.sub(r",\s*([}\]])", r"\1", candidate),
        ):
            try:
                data = json.loads(text_try)
                if isinstance(data, list):
                    return data
            except json.JSONDecodeError:
                continue

    # 2. Fallback recovery: if small LLM hit max_tokens mid-array, recover all complete {...} objects
    recovered: List[Dict] = []
    decoder = json.JSONDecoder()
    idx = 0
    while idx < len(cleaned):
        brace = cleaned.find("{", idx)
        if brace == -1:
            break
        try:
            obj, end = decoder.raw_decode(cleaned[brace:])
            if isinstance(obj, dict):
                recovered.append(obj)
            idx = brace + end
        except json.JSONDecodeError:
            idx = brace + 1
    return recovered


def _filter_items(items: List[Dict]) -> List[Dict]:
    """Automatic Quality Filter: Semantic Deduplication (>0.85) + Distractor Overlap Check (>0.88)."""
    kept = []
    kept_q_vecs = []

    for item in items:
        if not isinstance(item, dict):
            continue
        q = str(item.get("mcq_question", "")).strip()
        ans = str(item.get("correct_answer", "")).strip()
        raw_dists = [str(d).strip() for d in item.get("distractors", []) if str(d).strip()]
        if not q or not ans or len(raw_dists) < 3:
            continue

        q_vec = models.embed_texts([q])[0]
        if any(float(np.dot(q_vec, prev)) > 0.85 for prev in kept_q_vecs):
            continue

        unique_dists = []
        opt_vecs = models.embed_texts([ans] + raw_dists)
        ans_vec = opt_vecs[0]
        dist_vecs = opt_vecs[1:]
        for d_txt, d_vec in zip(raw_dists, dist_vecs):
            if float(np.dot(ans_vec, d_vec)) > 0.88:
                continue
            if any(d_txt.lower() == u.lower() for u in unique_dists):
                continue
            unique_dists.append(d_txt)
        unique_dists = unique_dists[:3] if len(unique_dists) >= 3 else raw_dists[:3]

        options = [ans] + unique_dists
        random.shuffle(options)
        correct_idx = options.index(ans)

        kept_q_vecs.append(q_vec)
        kept.append({
            "flashcard_front": str(item.get("flashcard_front", q)).strip(),
            "flashcard_back": str(item.get("flashcard_back", ans)).strip(),
            "question": q,
            "options": options,
            "correct_index": correct_idx,
            "explanation": str(item.get("explanation", "")).strip(),
            "topic_name": str(item.get("topic_name", "Core Concepts")).strip(),
        })
    return kept


def generate_study_bundle(
    context_text: str,
    num_items: int = 5,
    topic_hint: str = "Course Concepts",
) -> List[Dict]:
    """
    Stage 2: Uses the shared Qwen3-VL-2B base model (and stage2 LoRA when added)
    to generate Flashcards + 4-Option MCQs (1 right + 3 plausible distractors + explanation) in one pass.
    """
    prompt = f"""Read the university lecture material below and create exactly {num_items} distinct study items.
Return ONLY a valid JSON array (no markdown fences, no extra commentary). Each object must contain:
- "topic_name": concise 2-4 word subtopic name (default "{topic_hint}")
- "flashcard_front": concise active-recall question or concept prompt
- "flashcard_back": clear, accurate answer grounded in the lecture
- "mcq_question": clear university exam multiple-choice question
- "correct_answer": exact right answer grounded in the lecture
- "distractors": array of EXACTLY 3 plausible but clearly WRONG options matching the same domain and style
- "explanation": 1-sentence explanation grounded in the lecture

Lecture Material:
{context_text[:6500]}
"""
    raw = models.generate_text(
        prompt=prompt,
        system_prompt="You are an expert university exam writer. Output strict valid JSON arrays only.",
        max_new_tokens=min(1800, 320 * max(num_items, 2)),
        adapter_name="stage2",
    )
    parsed = _parse_json_array(raw)
    return _filter_items(parsed)
