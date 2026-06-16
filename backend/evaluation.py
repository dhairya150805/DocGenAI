"""
Evaluation Module — BLEU and ROUGE scoring for generated text.
"""

import logging
from collections import Counter
import math

logger = logging.getLogger(__name__)


def _tokenize(text: str) -> list[str]:
    """Simple whitespace + punctuation tokenizer."""
    import re
    return re.findall(r"\w+", text.lower())


def _ngrams(tokens: list[str], n: int) -> list[tuple]:
    return [tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)]


def compute_bleu(generated: str, reference: str, max_n: int = 4) -> float:
    """Compute corpus-level BLEU score (single pair)."""
    gen_tokens = _tokenize(generated)
    ref_tokens = _tokenize(reference)

    if not gen_tokens or not ref_tokens:
        return 0.0

    precisions = []
    for n in range(1, max_n + 1):
        gen_ngrams = _ngrams(gen_tokens, n)
        ref_ngrams = _ngrams(ref_tokens, n)

        if not gen_ngrams:
            precisions.append(0.0)
            continue

        ref_counts = Counter(ref_ngrams)
        clipped = 0
        gen_counts = Counter(gen_ngrams)
        for ng, count in gen_counts.items():
            clipped += min(count, ref_counts.get(ng, 0))

        precisions.append(clipped / len(gen_ngrams))

    # If any precision is 0, BLEU is 0
    if any(p == 0 for p in precisions):
        return 0.0

    # Geometric mean of precisions
    log_avg = sum(math.log(p) for p in precisions) / len(precisions)

    # Brevity penalty
    bp = 1.0
    if len(gen_tokens) < len(ref_tokens):
        bp = math.exp(1 - len(ref_tokens) / len(gen_tokens))

    return round(min(bp * math.exp(log_avg), 1.0), 4)


def _rouge_n(generated: str, reference: str, n: int) -> float:
    """Compute ROUGE-N F1 score."""
    gen_tokens = _tokenize(generated)
    ref_tokens = _tokenize(reference)

    gen_ng = _ngrams(gen_tokens, n)
    ref_ng = _ngrams(ref_tokens, n)

    if not ref_ng or not gen_ng:
        return 0.0

    ref_counts = Counter(ref_ng)
    gen_counts = Counter(gen_ng)

    overlap = 0
    for ng, count in gen_counts.items():
        overlap += min(count, ref_counts.get(ng, 0))

    precision = overlap / len(gen_ng) if gen_ng else 0.0
    recall = overlap / len(ref_ng) if ref_ng else 0.0

    if precision + recall == 0:
        return 0.0

    f1 = 2 * precision * recall / (precision + recall)
    return round(f1, 4)


def _lcs_length(a: list, b: list) -> int:
    """Compute length of longest common subsequence."""
    m, n = len(a), len(b)
    if m == 0 or n == 0:
        return 0
    # Space-optimized LCS
    prev = [0] * (n + 1)
    for i in range(1, m + 1):
        curr = [0] * (n + 1)
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                curr[j] = prev[j - 1] + 1
            else:
                curr[j] = max(prev[j], curr[j - 1])
        prev = curr
    return prev[n]


def _rouge_l(generated: str, reference: str) -> float:
    """Compute ROUGE-L F1 score."""
    gen_tokens = _tokenize(generated)
    ref_tokens = _tokenize(reference)

    if not gen_tokens or not ref_tokens:
        return 0.0

    lcs = _lcs_length(gen_tokens, ref_tokens)

    precision = lcs / len(gen_tokens)
    recall = lcs / len(ref_tokens)

    if precision + recall == 0:
        return 0.0

    f1 = 2 * precision * recall / (precision + recall)
    return round(f1, 4)


def evaluate_text(generated_text: str, reference_text: str) -> dict:
    """Run all evaluation metrics and return scores."""
    return {
        "bleu": compute_bleu(generated_text, reference_text),
        "rouge1": _rouge_n(generated_text, reference_text, 1),
        "rouge2": _rouge_n(generated_text, reference_text, 2),
        "rougeL": _rouge_l(generated_text, reference_text),
    }
