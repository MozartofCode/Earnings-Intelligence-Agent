#!/usr/bin/env python3
"""Earnings-call transcript statistics. Stdlib only.

Usage
  python3 transcript_stats.py CURRENT.txt [--prior PRIOR.txt] [--pairs 12]

Reads plain-text transcripts (save the call text to a file first). Splits prepared
remarks from Q&A, drops the operator script and the safe-harbor paragraph, separates
analyst questions from management answers, and counts the lexicon categories in
../references/lexicons.md per 1,000 words (prefix wildcards, multi-word phrases,
negation flip for positives). With --prior it reports changes vs. the prior call and
the topics (two-word phrases) that appeared or disappeared.

Output JSON: sections (words + per-1k rates + top terms), composites (net_tone,
hedge_index, conviction_ratio, numbers_per_1k), deflection phrases with context,
qa_pairs for evasiveness scoring, and deltas when --prior is given.
Rates depend on transcript source and company: compare a company with its own prior
calls, not with fixed norms.
"""
import argparse
import collections
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
LEX = os.path.join(HERE, "..", "references", "lexicons.md")
CATS = {"1": "uncertainty", "2": "weak_modal", "3": "strong_modal", "4": "constraining", "5": "litigious", "6": "negative", "7": "positive"}
NEGATORS = {"not", "no", "never", "neither", "nor", "without", "hardly", "barely", "isn't", "wasn't", "aren't", "don't", "didn't", "won't"}
STOP = set("the a an and or of to in on for with at by from as is are was were be been it its this that these those we our you your they their i he she "
           "will would can could should may might have has had do does did not no so but if than then there here about into over more most very also just "
           "which what who how when where why all any some each other such only own same too s t don now quarter year think going really know".split())


def load_lexicon(path=LEX):
    text = open(path, encoding="utf-8").read()
    lex = {}
    for m in re.finditer(r"^## (\d)\. [^\n]+\n", text, re.M):
        num = m.group(1)
        if num not in CATS:
            continue
        body = ""
        for line in text[m.end():].split("\n"):
            if line.startswith("#"):
                break
            if line.count(",") >= 5:  # the term list is the comma-heavy line under the heading
                body = line
                break
        terms = []
        for raw in body.split(","):
            t = re.sub(r"\([^)]*\)", "", raw).strip().strip(".").lower()
            if t:
                terms.append(t)
        lex[CATS[num]] = terms
    sup = re.search(r"\*\*Deflection phrases:\*\*(.*)", text)
    lex["deflection"] = [x.lower() for x in re.findall(r"\"([^\"]+)\"", sup.group(1))] if sup else []
    eup = re.search(r"\*\*Euphemisms for deterioration:\*\*(.*)", text)
    lex["euphemism"] = [re.sub(r"\([^)]*\)", "", x).strip().strip(".").lower() for x in eup.group(1).split(",")] if eup else []
    return lex


def term_rx(term):
    term = term.replace("[name]", r"\w+")
    star = term.endswith("*")
    core = re.escape(term.rstrip("*")).replace(r"\ ", r"\s+").replace(r"\\w\+", r"\w+")
    return re.compile(r"(?<![\w'])" + core + (r"[\w'-]*" if star else r"(?![\w'])"), re.I)


def compile_lex(lex):
    return {cat: sorted(((t, term_rx(t)) for t in terms), key=lambda x: -len(x[0])) for cat, terms in lex.items()}


def count(text, clex):
    """Per category: hits and top terms. Multi-word phrases first, then masked."""
    words = re.findall(r"[A-Za-z][\w'-]*", text)
    n = max(len(words), 1)
    out = {}
    for cat, pats in clex.items():
        t = text
        c = collections.Counter()
        for term, rx in pats:
            def hit(m, term=term):
                if cat == "positive":
                    before = re.findall(r"[\w']+", t[max(0, m.start() - 40):m.start()].lower())[-3:]
                    if NEGATORS & set(before):
                        c["(negated) " + term] += 0
                        return m.group(0)
                c[term] += 1
                return " " * len(m.group(0))
            t = rx.sub(hit, t)
        hits = sum(c.values())
        out[cat] = {"hits": hits, "per_1k": round(1000.0 * hits / n, 2), "top": [k for k, v in c.most_common(6) if v]}
    nums = len(re.findall(r"\$?\d[\d,.]*\s*(%|percent|billion|million|bps|basis points)?", text))
    return n, out, round(1000.0 * nums / n, 2)


def split_call(text):
    paras = [p.strip() for p in re.split(r"\n\s*\n|\n(?=[A-Z][\w .,'-]{1,60}(?:--|:|\n))", text) if p.strip()]
    paras = [p for p in paras if not re.search(r"forward-looking statements|safe harbor", p, re.I)]
    qa_start = None
    total = sum(len(p.split()) for p in paras) or 1
    seen = 0
    for i, p in enumerate(paras):
        seen += len(p.split())
        if seen < 0.15 * total:  # ignore a Q&A heading in a header or table of contents
            continue
        if re.search(r"question[- ]and[- ]answer|(open|turn) (it|the call|the line)s? (up |over )?(for|to) questions|first question (comes|is from)|we will now begin the question", p, re.I):
            qa_start = i
            break
    prepared = paras[:qa_start] if qa_start is not None else paras
    qa = paras[qa_start:] if qa_start is not None else []
    is_operator = lambda p: bool(re.match(r"(operator|conference operator)\b", p, re.I)) or len(p) < 40
    prepared = [p for p in prepared if not is_operator(p)]
    questions, answers, pairs, cur_q = [], [], [], None
    for p in qa:
        if is_operator(p):
            continue
        tail = p[-250:]
        if "?" in tail or re.match(r".{0,80}\b(analyst|research|securities|capital markets|morgan|goldman|bank)\b", p, re.I):
            questions.append(p)
            cur_q = p
        else:
            answers.append(p)
            if cur_q is not None:
                pairs.append({"question": cur_q[-350:], "answer": p[:700]})
                cur_q = None
    return {"prepared": "\n".join(prepared), "questions": "\n".join(questions), "answers": "\n".join(answers), "qa_found": qa_start is not None}, pairs


def bigrams(text):
    w = [x.lower() for x in re.findall(r"[A-Za-z][\w'-]+", text)]
    return collections.Counter(" ".join(p) for p in zip(w, w[1:]) if p[0] not in STOP and p[1] not in STOP and len(p[0]) > 2 and len(p[1]) > 2)


def analyse(path, clex, npairs):
    text = open(path, encoding="utf-8", errors="replace").read()
    parts, pairs = split_call(text)
    res = {"file": path, "qa_found": parts["qa_found"], "sections": {}}
    for name in ("prepared", "answers", "questions"):
        n, cats, nums = count(parts[name], clex)
        res["sections"][name] = {"words": n, "numbers_per_1k": nums, "categories": cats}
    def comp(sec):
        c = res["sections"][sec]["categories"]
        pos, neg = c["positive"]["hits"], c["negative"]["hits"]
        return {"net_tone": round((pos - neg) / max(pos + neg, 1), 3),
                "hedge_index": round(c["uncertainty"]["per_1k"] + c["weak_modal"]["per_1k"], 2),
                "conviction_ratio": round(c["strong_modal"]["hits"] / max(c["weak_modal"]["hits"], 1), 2)}
    res["composites"] = {"prepared": comp("prepared"), "answers": comp("answers")}
    defl = []
    for term, rx in clex.get("deflection", []):
        for m in rx.finditer(parts["answers"]):
            defl.append({"phrase": term, "context": re.sub(r"\s+", " ", parts["answers"][max(0, m.start() - 120): m.end() + 120])})
    res["deflections"] = defl[:15]
    res["qa_pairs"] = pairs[:npairs]
    res["qa_pairs_total"] = len(pairs)
    res["_bigrams"] = bigrams(parts["prepared"] + "\n" + parts["answers"])
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("current"); ap.add_argument("--prior"); ap.add_argument("--pairs", type=int, default=12)
    a = ap.parse_args()
    clex = compile_lex(load_lexicon())
    cur = analyse(a.current, clex, a.pairs)
    out = {k: v for k, v in cur.items() if not k.startswith("_")}
    if a.prior:
        pri = analyse(a.prior, clex, 0)
        deltas = {}
        for sec in ("prepared", "answers"):
            deltas[sec] = {cat: round(cur["sections"][sec]["categories"][cat]["per_1k"] - pri["sections"][sec]["categories"][cat]["per_1k"], 2)
                           for cat in cur["sections"][sec]["categories"]}
            deltas[sec]["hedge_index"] = round(cur["composites"][sec]["hedge_index"] - pri["composites"][sec]["hedge_index"], 2)
            deltas[sec]["net_tone"] = round(cur["composites"][sec]["net_tone"] - pri["composites"][sec]["net_tone"], 3)
        cb, pb = cur["_bigrams"], pri["_bigrams"]
        new = [k for k, v in cb.most_common(400) if v >= 3 and pb.get(k, 0) == 0][:15]
        dropped = [k for k, v in pb.most_common(400) if v >= 3 and cb.get(k, 0) == 0][:15]
        out["prior"] = {"file": a.prior, "composites": pri["composites"], "words": {s: pri["sections"][s]["words"] for s in pri["sections"]}}
        out["deltas_per_1k"] = deltas
        out["new_topics"], out["dropped_topics"] = new, dropped
    out["notes"] = ["Rates vary by company and transcript source; judge changes against the company's own prior calls.",
                    "Questions/answers are split heuristically (question marks, analyst/bank names); check a few pairs.",
                    "qa_found=false means no Q&A marker was found: everything is treated as prepared remarks."]
    print(json.dumps(out, separators=(",", ":")))


if __name__ == "__main__":
    main()
