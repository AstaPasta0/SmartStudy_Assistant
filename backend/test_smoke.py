r"""
Fast local smoke test (runs in ~1 second without loading heavy AI models).
Run from project root:
    backend\.venv\Scripts\python.exe backend\test_smoke.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from services.stage3_math import bkt_update, review_fsrs_card, compute_topic_schedule
from services.stage2_quiz import _parse_json_array


def main():
    # 1. Test BKT math (right increases mastery, wrong decreases mastery)
    p0 = 0.35
    p_right = bkt_update(p0, True)
    p_wrong = bkt_update(p0, False)
    assert p_right > p0, f"Expected BKT right > {p0}, got {p_right}"
    assert p_wrong < p_right, f"Expected BKT wrong < right, got {p_wrong}"

    # 2. Test FSRS-6 state serialization & scheduling
    card_json, due_at = review_fsrs_card(None, 3)
    assert card_json and due_at is not None
    schedule = compute_topic_schedule(
        [
            {"topic_name": "Weak Topic", "bkt_mastery": 0.40, "fsrs_card_json": card_json, "attempts_count": 3},
            {"topic_name": "Strong Topic", "bkt_mastery": 0.90, "fsrs_card_json": card_json, "attempts_count": 5},
        ],
        exam_date_str="2026-12-10",
    )
    assert schedule[0]["topic_name"] == "Weak Topic"
    assert schedule[0]["status"] == "weak"

    # 3. Test Stage 2 JSON parser with dirty trailing commas & markdown fences
    dirty = '```json\n[{"mcq_question": "Test?", "correct_answer": "A", "distractors": ["B", "C", "D",],}]\n```'
    parsed = _parse_json_array(dirty)
    assert len(parsed) == 1 and parsed[0]["mcq_question"] == "Test?"

    print("[PASS] All SmartStudy Stage 2 & Stage 3 smoke tests passed!")


if __name__ == "__main__":
    main()
