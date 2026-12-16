#!/usr/bin/env python3
"""Score one cold email against the automatic checklist points, house rules and step-1 deliverability rules.

  python3 score_email.py --subject "records" --body-file email.txt [--step 1]

Exit code 0: 5 or more of 6 automatic points and no FAIL. Warnings do not change the exit code.
Edit BANNED and SPAM_SUBJECT for your own house rules.
"""
import argparse
import re
import sys

BANNED = re.compile(r"\b(synergy|leverage|delve|seamless|robust|ecosystem|motion|game[- ]changer|revolutioni[sz]e)\b", re.I)
SPAM_SUBJECT = re.compile(r"\b(free|urgent|guarantee|act now|limited time|\$\$)\b", re.I)
FAIL_PHRASES = re.compile(r"15 minutes|click here|100% guaranteed", re.I)
DASHES = re.compile("[\u2013\u2014]")
LINK = re.compile(r"https?://|www\.|\b[a-z0-9-]+\.(com|io|ai|co|net|org|xyz|app)\b", re.I)
SIGNOFF = re.compile(r"^(thanks|thank you|best|cheers|regards|reply \"?no\"?|reply stop|ps:?$|--)", re.I)
VAR = re.compile(r"\{\{[^}]+\}\}")
SPIN = re.compile(r"\{[^{}]*\|[^{}]*\}")
LONG_NUMBER = re.compile(r"\$?\d{1,3}(,\d{3})+")


def strip_spin(text):
    return SPIN.sub(lambda m: m.group(0)[1:-1].split("|")[0], text)


def body_lines(body):
    out = []
    for ln in body.strip().splitlines():
        if SIGNOFF.match(ln.strip()):
            break
        out.append(ln)
    return out


def syllables(word):
    w = word.lower()
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups) - (1 if w.endswith("e") and len(groups) > 1 else 0)
    return max(1, n)


def grade(text):
    sents = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    words = re.findall(r"[A-Za-z']+", text)
    if not sents or not words:
        return 0.0
    syl = sum(syllables(w) for w in words)
    return 0.39 * len(words) / len(sents) + 11.8 * syl / len(words) - 15.59


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--subject", required=True)
    p.add_argument("--body-file", required=True)
    p.add_argument("--step", type=int, default=1)
    a = p.parse_args()
    with open(a.body_file, encoding="utf-8") as fh:
        body = fh.read()
    main_text = "\n".join(body_lines(body))
    plain = strip_spin(VAR.sub("X", main_text))
    words = re.findall(r"\b\w[\w'-]*\b", plain)
    points, fails, warns = 0, [], []

    def point(ok, label):
        nonlocal points
        points += 1 if ok else 0
        print(f"{'PASS' if ok else 'MISS'} {label}")

    point(len(words) < 65, f"1 under 65 words ({len(words)})")
    g = grade(plain)
    point(g <= 9, f"4 easy to read (grade {g:.1f})")
    subj_words = strip_spin(a.subject).split()
    point(1 <= len(subj_words) <= 3 and a.subject == a.subject.lower() and not re.search(r"\d", a.subject)
          and not SPAM_SUBJECT.search(a.subject), f"5 subject 1 to 3 words, lowercase ({a.subject!r})")
    first = next((ln for ln in main_text.splitlines()
                  if ln.strip() and not re.match(r"^(hi|hey|hello)\b", strip_spin(ln.strip()), re.I)), "")
    point(len(strip_spin(first).split()) >= 6, "6 first line carries content (preview)")
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", main_text) if s.strip()]
    spun = sum(1 for s in sentences if SPIN.search(s))
    point(sentences and spun == len(sentences), f"7 spintax on every sentence ({spun}/{len(sentences)})")
    point(not re.search(r"saw your (post|tweet|article)|love what you", main_text, re.I), "10 no generic personalisation")

    if DASHES.search(body):
        fails.append("em or en dash")
    if BANNED.search(body):
        fails.append(f"banned word: {BANNED.search(body).group(0)}")
    for m in SPIN.finditer(main_text):
        if VAR.search(m.group(0)) or re.search(r"\d", m.group(0)):
            fails.append(f"variable or number inside spintax: {m.group(0)[:40]}")
    if a.step == 1:
        if LINK.search(strip_spin(main_text)):
            fails.append("link or domain in step 1")
        if FAIL_PHRASES.search(body):
            fails.append(f"phrase: {FAIL_PHRASES.search(body).group(0)}")
        if LONG_NUMBER.search(main_text):
            warns.append("long number: write 100k, not 100,000")
        if len(subj_words) >= 2 and not SPIN.search(a.subject):
            warns.append("subject of 2+ words has no spin block")
    blocks = len(SPIN.findall(main_text))
    if blocks and len(words) / blocks > 5:
        warns.append(f"spin density: {len(words) / blocks:.1f} words per block (aim for 3 to 5)")
    if len(VAR.findall(main_text)) > 5:
        warns.append("more than 5 variables")

    for f in fails:
        print(f"FAIL {f}")
    for w in warns:
        print(f"WARN {w}")
    print(f"automatic points: {points}/6")
    for j in ("2 strong first offer", "3 one industry, one persona", "8 proof from their industry",
              "9 offer tied to a role-level pain"):
        print(f"JUDGE {j}")
    sys.exit(0 if points >= 5 and not fails else 1)


if __name__ == "__main__":
    main()
