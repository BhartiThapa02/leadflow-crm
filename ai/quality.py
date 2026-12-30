"""AI feature 4: measure how well enquiries are read, using 30 samples with known answers."""

import json
import time
from pathlib import Path

from django.conf import settings

from . import gemini
from .models import QualityRun
from .reader import read_with_gemini
from .rules import read_with_rules

SAMPLES = Path(__file__).parent / "data" / "sample_enquiries.json"
FIELDS = ["urgency", "budget", "people", "need"]


def is_correct(field, expected, got):
    if field == "need":
        # Many wordings are right, so look for any one of the listed words.
        return any(word in str(got).lower() for word in expected)
    return expected == got


def run_quality_check(use_gemini, pause=0, on_progress=lambda done, total: None):
    samples = json.loads(SAMPLES.read_text(encoding="utf-8"))
    correct = dict.fromkeys(FIELDS, 0)
    mistakes, failed, total_ms, cost, last_error = [], 0, 0, 0.0, ""

    for number, sample in enumerate(samples, 1):
        if use_gemini:
            try:
                answer, usage = read_with_gemini(sample["message"])
            except gemini.AIUnavailable as error:
                # A failed answer counts as wrong, or the score would look better than it is.
                failed, last_error = failed + 1, str(error)
                on_progress(number, len(samples))
                time.sleep(pause)
                continue
            got, ms, cost = answer.model_dump(), usage.ms, cost + usage.cost
        else:
            started = time.monotonic()
            got = read_with_rules(sample["message"])
            ms = (time.monotonic() - started) * 1000
        total_ms += ms
        for field in FIELDS:
            if is_correct(field, sample[field], got[field]):
                correct[field] += 1
            else:
                mistakes.append(
                    {
                        "message": sample["message"],
                        "field": field,
                        "expected": sample[field],
                        "got": got[field],
                    }
                )
        on_progress(number, len(samples))
        if number < len(samples):
            time.sleep(pause)

    answered = len(samples) - failed
    if answered == 0:
        raise gemini.AIUnavailable(f"Every sample failed. Last error: {last_error}")
    accuracy = {f: round(100 * correct[f] / len(samples)) for f in FIELDS}
    accuracy["overall"] = round(100 * sum(correct.values()) / (len(samples) * len(FIELDS)))
    return QualityRun.objects.create(
        reader=settings.GEMINI_MODEL if use_gemini else "rules",
        samples=len(samples),
        failed=failed,
        accuracy=accuracy,
        mistakes=mistakes,
        average_ms=round(total_ms / answered),
        cost_per_1000=round(cost / answered * 1000, 4),
    )
