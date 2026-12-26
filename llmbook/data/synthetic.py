"""卷 2 公共合成语料：四领域（故事/代码/对话/百科）与带噪声清洗测试集。

所有生成仅依赖标准库与固定 seed，不下载外部数据；教学上用于把“数据画像—
清洗去重—配比课程”的因果链跑通，数值不代表真实网页语料分布。
"""

from __future__ import annotations

import random
import re
from collections import Counter

DOMAINS = ("story", "code", "dialogue", "encyclopedia")
DOMAIN_FRACTIONS = {"story": 0.40, "code": 0.25, "dialogue": 0.20, "encyclopedia": 0.15}

_NAMES = [
    "Mira", "Tomas", "Lina", "Owen", "Priya", "Jonas", "Sofia", "Kai",
    "Nora", "Emil", "Aisha", "Bruno", "Clara", "Dimitri", "Elena", "Felix",
]
_OBJECTS = [
    "lantern", "compass", "map", "key", "bicycle", "drum", "kite", "seed",
    "clock", "bottle", "blanket", "notebook", "camera", "bell",
]
_PLACES = [
    "harbor", "market", "forest", "station", "library", "bridge", "valley",
    "orchard", "museum", "village", "lighthouse", "courtyard",
]
_VERBS = [
    "repair", "carry", "hide", "paint", "trade", "open", "clean", "study",
    "pack", "return", "share", "test",
]
_PAST = [
    "walked", "hurried", "wandered", "sailed", "climbed", "raced",
    "skipped", "travelled", "paused", "walked back",
]
_ADJS = [
    "small", "bright", "old", "quiet", "wooden", "silver", "warm", "strange",
    "broken", "fresh", "noisy", "gentle",
]
_COMPANIONS = [
    "a neighbor", "a younger cousin", "an old friend", "a local baker",
    "a curious child", "a tired sailor", "a quiet student", "a helpful guide",
]
_TIMES = ["sunset", "noon", "rain", "the evening bell", "the morning train"]
_FUNCTIONS = [
    "count_words", "normalize_rows", "merge_scores", "filter_items",
    "scale_values", "rank_candidates", "summarize_runs", "clean_columns",
]
_COMMENTS = [
    "keep the loop simple for the small CPU demo",
    "the threshold is fixed for reproducibility",
    "return one scalar so the caller can log it",
    "enumerate keeps the index explicit for teaching",
    "the scale factor controls numerical range",
]
_TOPICS = [
    ("photosynthesis", "biochemical process", "converts light energy into chemical energy", "Merlin", "biology"),
    ("plate tectonics", "geological theory", "explains the slow motion of large crustal plates", "Wegener", "earth science"),
    ("inflation", "economic concept", "measures the change in average price levels", "Fisher", "economics"),
    ("coral reef", "marine ecosystem", "supports dense communities in shallow tropical water", "Darwin", "ecology"),
    ("compiler", "software tool", "translates source code into machine instructions", "Backus", "computer science"),
    ("monsoon", "seasonal wind system", "reverses direction between summer and winter", "Halley", "meteorology"),
    ("baroque", "artistic style", "emphasizes contrast, ornament, and dramatic movement", "Wolfflin", "art history"),
    ("vaccine", "medical preparation", "trains the immune system to recognize a pathogen", "Pasteur", "medicine"),
    ("binary search", "algorithm", "halves the search interval after each comparison", "Bentley", "computer science"),
    ("soil erosion", "land process", "moves topsoil through water, wind, or gravity", "Baer", "geography"),
]
_ZH_NAMES = ["阿宁", "小林", "阿远", "小周", "阿青", "小满"]
_ZH_OBJECTS = ["灯笼", "地图", "钥匙", "风筝", "种子", "笔记本"]
_ZH_PLACES = ["码头", "旧集市", "松树林", "车站", "图书馆", "石桥"]
_ZH_VERBS = ["修理", "保管", "藏好", "修补", "整理", "收好"]
_ZH_COMPANIONS = ["邻居", "表弟", "老朋友", "街角的面包师", "一个好奇的孩子"]
_ZH_ENC = [
    ("光合作用", "生物过程", "把光能转化为化学能", "生物学"),
    ("板块构造", "地质理论", "解释地壳大板块的缓慢运动", "地球科学"),
    ("通货膨胀", "经济概念", "衡量平均价格水平的变化", "经济学"),
    ("珊瑚礁", "海洋生态系统", "支持热带浅海的高密度生物群落", "生态学"),
    ("编译器", "软件工具", "把源代码翻译成机器指令", "计算机科学"),
    ("季风", "季节性风系", "在冬夏之间改变方向", "气象学"),
]

_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]|[^\s]")


def profile_tokens(text: str) -> int:
    """画像 Lab 使用的教学 token：英文词块/数字/中文单字/标点各计 1。"""
    return len(_TOKEN_RE.findall(text))


def _domain_counts(n_docs: int) -> dict[str, int]:
    raw = {d: n_docs * DOMAIN_FRACTIONS[d] for d in DOMAINS}
    counts = {d: int(v) for d, v in raw.items()}
    left = n_docs - sum(counts.values())
    for d in sorted(DOMAINS, key=lambda x: (-(raw[x] - counts[x]), x))[:left]:
        counts[d] += 1
    return counts


def _story(rng: random.Random, zh: bool) -> str:
    if zh:
        return (
            f"从前，{rng.choice(_ZH_NAMES)}在{rng.choice(_ZH_PLACES)}发现了一个{rng.choice(['小', '旧的', '明亮的'])}{rng.choice(_ZH_OBJECTS)}。"
            f"{rng.choice(_ZH_NAMES)}想在天黑前{rng.choice(_ZH_VERBS)}它，于是请{rng.choice(_ZH_COMPANIONS)}一起想办法。"
            f"他们穿过{rng.choice(_ZH_PLACES)}，终于把它带回了家。"
        )
    name = rng.choice(_NAMES)
    other = rng.choice([n for n in _NAMES if n != name])
    return (
        f"Once upon a time, {name} found a {rng.choice(_ADJS)} {rng.choice(_OBJECTS)} near the {rng.choice(_PLACES)}. "
        f"{name} wanted to {rng.choice(_VERBS)} it before {rng.choice(_TIMES)}, so {name} asked {rng.choice(_COMPANIONS)} for help. "
        f"Together with {other}, they {rng.choice(_PAST)} across the {rng.choice(_PLACES)} and returned home before dark."
    )


def _code(rng: random.Random) -> str:
    fn = rng.choice(_FUNCTIONS) + "_" + rng.choice(["v1", "v2", "demo", "small", "alt"])
    scale = rng.choice(["1", "2", "0.5", "3", "10"])
    threshold = rng.choice(["0", "1", "2", "-1", "5"])
    comment = rng.choice(_COMMENTS)
    return (
        f"def {fn}(values, scale={scale}):\n"
        f"    total = 0\n"
        f"    for idx, value in enumerate(values):\n"
        f"        if value > {threshold}:\n"
        f"            total += (value - {threshold}) * scale\n"
        f"    return total\n"
        f"# {comment}\n"
    )


def _dialogue(rng: random.Random) -> str:
    a, b = rng.sample(_NAMES, 2)
    obj = rng.choice(_OBJECTS)
    place = rng.choice(_PLACES)
    return (
        f"{a}: Have you seen my {rng.choice(_ADJS)} {obj}?\n"
        f"{b}: I think it is near the {place}, beside the {rng.choice(_OBJECTS)}.\n"
        f"{a}: Thanks, I will {rng.choice(_VERBS)} it after {rng.choice(_TIMES)}.\n"
        f"{b}: Let me know if you need help; I can {rng.choice(_VERBS)} it with you.\n"
        f"{a}: That sounds {rng.choice(['useful', 'kind', 'fair', 'simple'])}. See you at the {rng.choice(_PLACES)}."
    )


def _encyclopedia(rng: random.Random, zh: bool) -> str:
    if zh:
        term, cat, prop, field = rng.choice(_ZH_ENC)
        return (
            f"{term}是一种{cat}，它能{prop}。它最早在{rng.choice(['十七世纪', '十九世纪', '二十世纪初', '二十世纪中叶'])}被系统描述，"
            f"后来被用于{rng.choice(['解释自然现象', '改进工程方法', '分析社会变化', '指导实验设计'])}。"
            f"由于它能够{prop}，{term}至今仍是{field}课程中的基础概念。"
        )
    term, cat, prop, researcher, field = rng.choice(_TOPICS)
    year = rng.choice([1665, 1789, 1859, 1912, 1936, 1957, 1974, 1998, 2012])
    use = rng.choice([
        "explain field observations", "design controlled experiments",
        "compare models across regions", "teach a core undergraduate unit",
        "evaluate predictions on new data",
    ])
    return (
        f"{term.capitalize()} is a {cat} that {prop}. It was described by {researcher} around {year}, "
        f"and later work used it to {use}. Because it {prop}, {term} is studied in {field} and "
        f"appears in {rng.choice(['introductory lectures', 'field guides', 'review articles', 'lab manuals'])}."
    )


def _unique_tag(rng: random.Random) -> str:
    """每篇文档的唯一归档标记：降低模板重合带来的近重复误判，同时不改变领域标签。"""
    token = " ".join("".join(rng.choice("0123456789abcdef") for _ in range(10)) for _ in range(3))
    return f" archive tag {token}."


def generate_corpus(
    n_docs: int = 2000,
    seed: int = 42,
    *,
    domain_counts: dict[str, int] | None = None,
    zh_every: int = 12,
) -> list[dict]:
    """生成四领域合成语料；默认 2000 篇，故事 40%/代码 25%/对话 20%/百科 15%。

    每篇返回 `{id, domain, lang, text, kind, duplicate_of, contaminated, pii_types, noise_type}`。
    故事与百科约每 12 篇穿插 1 篇中文，其余为英文；长度随领域变化。
    """
    if n_docs < 1:
        raise ValueError("n_docs 必须 >=1")
    counts = dict(domain_counts) if domain_counts is not None else _domain_counts(n_docs)
    if any(k not in DOMAINS for k in counts) or any(v < 0 for v in counts.values()):
        raise ValueError("domain_counts 只能包含四个领域且计数非负")
    total = sum(counts.values())
    if total != n_docs:
        raise ValueError(f"domain_counts 合计 {total} 与 n_docs={n_docs} 不一致")
    rng = random.Random(seed)
    docs: list[dict] = []
    counters = Counter()
    for domain in DOMAINS:
        for _ in range(counts.get(domain, 0)):
            i = len(docs)
            zh = domain in ("story", "encyclopedia") and zh_every > 0 and (counters[domain] % zh_every == zh_every - 1)
            if domain == "story":
                text = _story(rng, zh)
            elif domain == "code":
                text = _code(rng)
            elif domain == "dialogue":
                text = _dialogue(rng)
            else:
                text = _encyclopedia(rng, zh)
            token = " ".join(
                "".join(rng.choice("0123456789abcdef") for _ in range(10)) for _ in range(6)
            )
            if domain == "code":
                text = text.rstrip() + f"\n# archive tag {token}.\n"
            else:
                text = text.rstrip() + f" archive tag {token}."
            counters[domain] += 1
            docs.append({
                "id": f"d{i:05d}", "domain": domain, "lang": "zh" if zh else "en",
                "text": text, "kind": "clean", "duplicate_of": None,
                "contaminated": False, "pii_types": [], "noise_type": None,
            })
    # 域内文档也做一次确定性打散，避免同域聚集给后续抽样带来位置偏置
    rng.shuffle(docs)
    for j, doc in enumerate(docs):
        doc["id"] = f"d{j:05d}"
    return docs


def _near_duplicate(text: str, _rng: random.Random) -> str:
    """追加一个短括号批注，保持字符 5-gram Jaccard 在 0.8 以上。"""
    return text.rstrip() + " (copy)"


def make_dirty_corpus(
    n_base: int = 1320,
    *,
    n_exact_dup: int = 40,
    n_near_dup: int = 40,
    n_pii: int = 30,
    n_contam: int = 20,
    n_noise_each: int = 20,
    seed: int = 42,
) -> tuple[list[dict], list[dict]]:
    """构造 2.2 Lab 的脏语料与基准样例。

    返回 `(docs, bench)`。`docs` 除干净文档外含注入的精确重复、近重复、PII、
    三类噪声（过短/符号占比过高/重复行）与污染文档；`bench` 为唯一基准句列表。
    注入标签保存在每篇文档的 `kind/duplicate_of/pii_types/noise_type/contaminated`。
    """
    rng = random.Random(seed)
    base = generate_corpus(n_base, seed=seed)
    docs: list[dict] = []
    for d in base:
        item = dict(d)
        item["pii_types"] = []
        item["contaminated"] = False
        docs.append(item)
    # 污染：把唯一基准句追加到前 n_contam 篇干净文档
    bench = [
        f"BENCH-{i:02d}: Which statement best explains the unique calibration case number {9000 + i}?"
        for i in range(n_contam)
    ]
    for i in range(n_contam):
        docs[i]["text"] = docs[i]["text"].rstrip() + "\n" + bench[i]
        docs[i]["contaminated"] = True
    clean_start = min(n_base, n_contam + n_pii)
    n_clean_pool = max(1, n_base - clean_start)
    # 精确重复（源只从已做 PII/污染注入之外的基础文档取）
    for i in range(n_exact_dup):
        src = docs[clean_start + ((i * 7 + 3) % n_clean_pool)]
        item = dict(src)
        item["id"] = f"exact-{i:03d}"
        item["kind"] = "exact_dup"
        item["duplicate_of"] = src["id"]
        item["pii_types"] = list(src.get("pii_types", []))
        docs.append(item)
    # 近重复
    for i in range(n_near_dup):
        src = docs[clean_start + ((i * 11 + 5) % n_clean_pool)]
        item = dict(src)
        item["id"] = f"near-{i:03d}"
        item["text"] = _near_duplicate(src["text"], rng)
        item["kind"] = "near_dup"
        item["duplicate_of"] = src["id"]
        item["pii_types"] = list(src.get("pii_types", []))
        docs.append(item)
    # PII（保留，占位符替换）
    for i in range(n_pii):
        doc = docs[i]
        email = f"user{i:02d}@example.org"
        phone = f"1380000{i:04d}"
        id_num = f"31010119900101{i:04d}"
        doc["text"] = doc["text"].rstrip() + f"\nContact: {email}; phone {phone}; ID {id_num}."
        doc["kind"] = "pii" if doc["kind"] == "clean" else doc["kind"]
        doc["pii_types"] = ["email", "phone", "id"]
    # 噪声：过短、符号占比过高、重复行
    for i in range(n_noise_each):
        docs.append({
            "id": f"short-{i:03d}", "domain": "noise", "lang": "en",
            "text": f"Short {i}.", "kind": "noise", "duplicate_of": None,
            "contaminated": False, "pii_types": [], "noise_type": "short",
        })
    for i in range(n_noise_each):
        docs.append({
            "id": f"symbols-{i:03d}", "domain": "noise", "lang": "en",
            "text": ("###!!!@@@***:::??? " * 4) + "alpha beta gamma delta epsilon zeta eta " + f"x{i}", "kind": "noise", "duplicate_of": None,
            "contaminated": False, "pii_types": [], "noise_type": "symbols",
        })
    for i in range(n_noise_each):
        docs.append({
            "id": f"repeat-{i:03d}", "domain": "noise", "lang": "en",
            "text": (f"Buy now cheap deal number {i}.\n" * 7).strip(), "kind": "noise", "duplicate_of": None,
            "contaminated": False, "pii_types": [], "noise_type": "repeated_lines",
        })
    order = list(range(len(docs)))
    rng.shuffle(order)
    docs = [docs[i] for i in order]
    return docs, bench


__all__ = ["DOMAINS", "DOMAIN_FRACTIONS", "generate_corpus", "make_dirty_corpus", "profile_tokens"]