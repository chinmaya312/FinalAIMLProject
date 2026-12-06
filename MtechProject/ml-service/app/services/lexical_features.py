"""
Richer name-matching features (pure Python, no extra dependencies).

Each function compares a query name with a watchlist candidate name and
returns a score in [0, 1]. They target the failure modes of a single
character-level ratio:

  jaro_winkler       - prefix-weighted character similarity (typos, transliteration)
  token_sort_ratio   - word-order invariant (reordering)
  token_set_ratio    - subset-tolerant (partial names, extra words)
  monge_elkan        - best match for every query word (reorder + partial)
  token_jaccard      - exact shared-word overlap
  trigram_jaccard    - character 3-gram overlap
  soundex_fraction   - phonetic agreement of words (spelling / transliteration)
  query_coverage     - share of query words found in the candidate
  candidate_coverage - share of candidate words found in the query
"""
from __future__ import annotations

from difflib import SequenceMatcher

LEXICAL_FEATURE_NAMES = [
    "jaro_winkler",
    "token_sort_ratio",
    "token_set_ratio",
    "monge_elkan",
    "token_jaccard",
    "trigram_jaccard",
    "soundex_fraction",
    "query_coverage",
    "candidate_coverage",
]


def _tokens(text: str) -> list[str]:
    return text.split()


def jaro(a: str, b: str) -> float:
    if a == b:
        return 1.0
    la, lb = len(a), len(b)
    if la == 0 or lb == 0:
        return 0.0
    window = max(max(la, lb) // 2 - 1, 0)
    a_matched = [False] * la
    b_matched = [False] * lb
    matches = 0
    for i, ca in enumerate(a):
        lo, hi = max(0, i - window), min(lb, i + window + 1)
        for j in range(lo, hi):
            if not b_matched[j] and b[j] == ca:
                a_matched[i] = b_matched[j] = True
                matches += 1
                break
    if matches == 0:
        return 0.0
    transpositions, k = 0, 0
    for i in range(la):
        if a_matched[i]:
            while not b_matched[k]:
                k += 1
            if a[i] != b[k]:
                transpositions += 1
            k += 1
    t = transpositions / 2
    return (matches / la + matches / lb + (matches - t) / matches) / 3


def jaro_winkler(a: str, b: str, prefix_scale: float = 0.1) -> float:
    j = jaro(a, b)
    prefix = 0
    for ca, cb in zip(a[:4], b[:4]):
        if ca != cb:
            break
        prefix += 1
    return j + prefix * prefix_scale * (1 - j)


def _ratio(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def token_sort_ratio(a: str, b: str) -> float:
    return _ratio(" ".join(sorted(_tokens(a))), " ".join(sorted(_tokens(b))))


def token_set_ratio(a: str, b: str) -> float:
    ta, tb = set(_tokens(a)), set(_tokens(b))
    inter = " ".join(sorted(ta & tb))
    rest_a = " ".join(sorted(ta - tb))
    rest_b = " ".join(sorted(tb - ta))
    s1 = inter
    s2 = (inter + " " + rest_a).strip()
    s3 = (inter + " " + rest_b).strip()
    if not inter:
        return _ratio(s2, s3)
    return max(_ratio(s1, s2), _ratio(s1, s3), _ratio(s2, s3))


def monge_elkan(a: str, b: str) -> float:
    """Average, over the words of `a`, of the best Jaro-Winkler match in `b`."""
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    return sum(max(jaro_winkler(x, y) for y in tb) for x in ta) / len(ta)


def token_jaccard(a: str, b: str) -> float:
    ta, tb = set(_tokens(a)), set(_tokens(b))
    return len(ta & tb) / len(ta | tb) if ta | tb else 0.0


def _ngrams(text: str, n: int = 3) -> set[str]:
    padded = f"  {text} "
    return {padded[i:i + n] for i in range(len(padded) - n + 1)}


def trigram_jaccard(a: str, b: str) -> float:
    na, nb = _ngrams(a), _ngrams(b)
    return len(na & nb) / len(na | nb) if na | nb else 0.0


def soundex(word: str) -> str:
    codes = {**dict.fromkeys("BFPV", "1"), **dict.fromkeys("CGJKQSXZ", "2"), **dict.fromkeys("DT", "3"),
             "L": "4", **dict.fromkeys("MN", "5"), "R": "6"}
    word = "".join(ch for ch in word.upper() if ch.isalpha())
    if not word:
        return ""
    out, last = word[0], codes.get(word[0], "")
    for ch in word[1:]:
        code = codes.get(ch, "")
        if code and code != last:
            out += code
        if ch not in "HW":
            last = code
    return (out + "000")[:4]


def soundex_fraction(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    sb = {soundex(t) for t in tb}
    return sum(1 for t in ta if soundex(t) in sb) / len(ta)


def _coverage(source: list[str], target: list[str], threshold: float = 0.88) -> float:
    if not source or not target:
        return 0.0
    return sum(1 for s in source if max(jaro_winkler(s, t) for t in target) >= threshold) / len(source)


def query_coverage(a: str, b: str) -> float:
    return _coverage(_tokens(a), _tokens(b))


def candidate_coverage(a: str, b: str) -> float:
    return _coverage(_tokens(b), _tokens(a))


def lexical_vector(query: str, candidate: str) -> list[float]:
    """Order matches LEXICAL_FEATURE_NAMES. Inputs must already be normalised."""
    return [
        jaro_winkler(query, candidate),
        token_sort_ratio(query, candidate),
        token_set_ratio(query, candidate),
        monge_elkan(query, candidate),
        token_jaccard(query, candidate),
        trigram_jaccard(query, candidate),
        soundex_fraction(query, candidate),
        query_coverage(query, candidate),
        candidate_coverage(query, candidate),
    ]
