"""MODEL 1 - skill extraction.

Pipeline (per document):
  clean -> section segmentation -> sentence split / tokenisation (spaCy when
  available) -> taxonomy matching with context rules -> overlap resolution
  (longest span wins) -> synonym normalisation to canonical skills ->
  required vs preferred classification -> optional semantic matching of
  out-of-vocabulary list items (string-normalised, then embedding similarity)
  -> structured fields (experience, education, responsibilities, entities).
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import date
from functools import lru_cache

from ml.config import PROCESSED_DIR
from ml.nlp.taxonomy import SKILL_BY_NAME, SKILLS, SkillDef
from ml.preprocessing.clean import clean_text, split_sentences

# ----------------------------------------------------------------- sections
_HEADERS: dict[str, list[str]] = {
    "responsibilities": ["responsibilities", "key responsibilities", "what you'll do", "what you will do",
                          "the role", "your role", "duties", "day to day", "in this role you will",
                          "role overview", "your impact"],
    "required": ["requirements", "qualifications", "required qualifications", "minimum qualifications",
                 "basic qualifications", "must have", "must-have", "must haves", "what you bring",
                 "what we're looking for", "what we are looking for", "who you are", "required skills",
                 "technical skills", "skills", "you have", "core skills", "key skills"],
    "preferred": ["preferred qualifications", "preferred", "nice to have", "nice-to-have", "bonus points",
                  "bonus", "good to have", "preferred skills", "pluses", "desirable", "extra credit",
                  "it would be great if you have", "additional skills"],
    "education": ["education", "academic background", "education & certifications"],
    "benefits": ["benefits", "perks", "what we offer", "why join us", "compensation"],
    "about": ["about us", "about the company", "who we are", "company overview", "about the team", "our team"],
    "experience": ["experience", "work experience", "professional experience", "employment history"],
    "projects": ["projects", "personal projects", "academic projects", "key projects", "selected projects"],
    "summary": ["summary", "profile", "professional summary", "objective"],
    "certifications": ["certifications", "certificates", "licenses & certifications"],
}
_HEADER_LOOKUP = {h: sec for sec, hs in _HEADERS.items() for h in hs}
_HEADER_RE = re.compile(
    r"^\s*(?:#+\s*)?(" + "|".join(sorted(map(re.escape, _HEADER_LOOKUP), key=len, reverse=True)) + r")\s*[:\-]?\s*(.*)$",
    re.I,
)

_PREFERRED_CUE = re.compile(
    r"\b(nice[- ]to[- ]have|(?:is|are|would be) (?:a )?(?:big |huge |strong )?plus|a plus\b|bonus|preferred|"
    r"good[- ]to[- ]have|desirable|familiarity with|exposure to|ideally|would be great|advantageous|"
    r"not required but|optional)\b",
    re.I,
)

_EXPERIENCE = re.compile(
    r"(\d{1,2})\s*(?:\+|plus)?\s*(?:(?:-|to)\s*(\d{1,2})\s*\+?)?\s*(?:years?|yrs?)\b", re.I)
_DEGREE_PATTERNS = [
    (4, re.compile(r"\b(ph\.?\s?d|doctorate|doctoral)\b", re.I)),
    (3, re.compile(r"\b(master'?s|masters|m\.?tech|mba|m\.sc|msc)\b", re.I)),
    (3, re.compile(r"\bM\.?S\.?(?!\s*(?:Excel|Office|SQL|Word|Teams))\b")),
    (2, re.compile(r"\b(bachelor'?s|bachelors|b\.?tech|b\.sc|bsc|undergraduate degree|b\.?e\.)\b", re.I)),
    (2, re.compile(r"\bB\.?S\.?\b")),
    (1, re.compile(r"\b(degree|graduate)\b", re.I)),
]
_EDU_SENT = re.compile(r"\b(bachelor'?s|master'?s|ph\.?d|b\.tech|m\.tech|degree in|graduate in)\b", re.I)
_DEGREE_LABEL = {4: "PhD", 3: "Master's", 2: "Bachelor's", 1: "Degree"}
_FIELD = re.compile(r"\bin\s+((?:[A-Z][A-Za-z]+|and|or|&|,|\s)+?)(?=,?\s*(?:or\s+(?:a\s+)?related|\.|;|$|\)|with))")

_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_RANGE = re.compile(
    rf"(?:({_MONTH})\s+)?((?:19|20)\d{{2}})\s*(?:-|to|–)\s*(?:(?:({_MONTH})\s+)?((?:19|20)\d{{2}})|(present|current|now|till date))",
    re.I,
)
_MONTH_IDX = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


@dataclass
class SkillMention:
    skill: str
    category: str
    kind: str
    requirement: str          # required | preferred
    section: str
    matched_text: str
    method: str               # taxonomy | taxonomy-context | normalized | semantic
    confidence: float
    sentence: str = ""


# ------------------------------------------------------------------ matcher
def _boundary(alias: str) -> str:
    return r"(?<![A-Za-z0-9])" + re.escape(alias) + r"(?![A-Za-z0-9+#&])"


@lru_cache(maxsize=1)
def _compiled():
    ci, cs = [], []
    owner: dict[tuple[str, bool], str] = {}
    for s in SKILLS:
        forms = [s.name] + list(s.aliases)
        for a in forms:
            if a.startswith("!"):
                cs.append(a[1:]); owner[(a[1:], True)] = s.name
            else:
                if len(a) <= 2 and a.lower() not in {"c#", "js"}:  # too ambiguous lower-cased
                    continue
                key = a.lower()
                if (key, False) not in owner:
                    ci.append(key); owner[(key, False)] = s.name
    # reference-data aliases (O*NET product names mapped onto canonical skills by ml/datasets/onet.py)
    ref = PROCESSED_DIR / "onet_reference.json"
    if ref.exists():
        for canon, extra in json.loads(ref.read_text()).get("aliases", {}).items():
            for a in extra:
                if canon in SKILL_BY_NAME and (a, False) not in owner:
                    ci.append(a); owner[(a, False)] = canon
    ci.sort(key=len, reverse=True)
    cs.sort(key=len, reverse=True)
    ci_re = re.compile("|".join(_boundary(a) for a in ci), re.I)
    cs_re = re.compile("|".join(_boundary(a) for a in cs))
    return ci_re, cs_re, owner


_LIST_CONTEXT = re.compile(r",|/|\band\b|\bor\b|\(|\)|:", re.I)
_GO_FALSE = re.compile(r"^Go(?:\s+(?:to|ahead|live|beyond|above|-to)|-)", re.I)


def _context_ok(token: str, text: str, start: int, end: int) -> bool:
    """Context rules for short, ambiguous case-sensitive aliases."""
    window = text[max(0, start - 25): end + 25]
    if token in ("R", "Go"):
        if token == "Go" and (_GO_FALSE.match(text[start:start + 12]) or start == 0 or text[start - 1] in ".\n"):
            return False
        return bool(_LIST_CONTEXT.search(window))
    return True


def find_skill_spans(text: str) -> list[tuple[int, int, str, str, str]]:
    """Return non-overlapping (start, end, canonical, matched_text, method)."""
    ci_re, cs_re, owner = _compiled()
    cands = []
    for m in ci_re.finditer(text):
        cands.append((m.start(), m.end(), owner[(m.group(0).lower(), False)], m.group(0), "taxonomy"))
    for m in cs_re.finditer(text):
        tok = m.group(0)
        if _context_ok(tok, text, m.start(), m.end()):
            cands.append((m.start(), m.end(), owner[(tok, True)], tok, "taxonomy-context"))
    # longest span wins, then earliest
    cands.sort(key=lambda c: (-(c[1] - c[0]), c[0]))
    taken: list[tuple[int, int]] = []
    out = []
    for c in cands:
        if any(not (c[1] <= a or c[0] >= b) for a, b in taken):
            continue
        taken.append((c[0], c[1]))
        out.append(c)
    out.sort(key=lambda c: c[0])
    return out


# --------------------------------------------------------------- segmenting
def segment(text: str, default: str = "required") -> list[tuple[str, str]]:
    """Split cleaned text into (section, line) pairs using header detection."""
    section = "intro"
    out: list[tuple[str, str]] = []
    for line in text.split("\n"):
        if not line.strip():
            continue
        m = _HEADER_RE.match(line)
        if m and (len(line) <= 60 or m.group(2)):
            hdr = m.group(1).lower()
            rest = m.group(2).strip()
            # "Skills: Python, SQL" (inline) or a bare header line
            if rest and len(line) > 60 and hdr not in ("skills", "technical skills", "nice to have", "preferred",
                                                        "bonus", "requirements", "must have", "good to have"):
                out.append((section, line))
                continue
            section = _HEADER_LOOKUP[hdr]
            if rest:
                out.append((section, rest))
            continue
        out.append((section, line))
    return out


def classify_requirement(section: str, sentence: str) -> str:
    if _PREFERRED_CUE.search(sentence):
        return "preferred"
    if section == "preferred":
        return "preferred"
    if section in ("about", "benefits"):
        return "preferred"
    return "required"


# ---------------------------------------------------------------- extractor
class SkillExtractor:
    """Taxonomy + rules skill extractor with optional spaCy and embeddings."""

    def __init__(self, use_spacy: bool = True, embedder=None, semantic_threshold: float = 0.80):
        self.nlp = None
        self.spacy_model = None
        if use_spacy:
            try:
                import spacy  # noqa: WPS433
                try:
                    self.nlp = spacy.load("en_core_web_sm", disable=["lemmatizer"])
                    self.spacy_model = "en_core_web_sm"
                except OSError:
                    self.nlp = spacy.blank("en")
                    self.nlp.add_pipe("sentencizer")
                    self.spacy_model = "blank:en (sentencizer)"
            except ImportError:
                self.nlp = None
        self.embedder = embedder
        self.semantic_threshold = semantic_threshold
        self._norm_alias = {}
        for s in SKILLS:
            for a in (s.name,) + s.aliases:
                a = a.lstrip("!")
                key = re.sub(r"[^a-z0-9+#]", "", a.lower())
                if len(key) >= 3:
                    self._norm_alias.setdefault(key, s.name)
        self._skill_vectors = None

    # -------------------------------------------------- fast batch path
    def extract(self, raw_text: str, already_clean: bool = False) -> list[SkillMention]:
        text = raw_text if already_clean else clean_text(raw_text)
        found: dict[str, SkillMention] = {}
        for section, line in segment(text):
            if section == "benefits":
                continue
            for sent in split_sentences(line) or [line]:
                if section == "education" or _EDU_SENT.search(sent):
                    continue  # "degree in Statistics" names a field of study, not a skill requirement
                for start, end, canon, matched, method in find_skill_spans(sent):
                    sd = SKILL_BY_NAME[canon]
                    req = classify_requirement(section, sent)
                    conf = 0.95 if method == "taxonomy" else 0.8
                    prev = found.get(canon)
                    if prev is None or (prev.requirement == "preferred" and req == "required"):
                        found[canon] = SkillMention(canon, sd.category, sd.kind, req, section, matched,
                                                    method, conf, sent[:240])
        return list(found.values())

    # -------------------------------------------- semantic normalisation
    def _semantic_candidates(self, text: str, known: set[str]) -> list[SkillMention]:
        """Map out-of-vocabulary list items ("Sci-kit Learn", "Postgre SQL")."""
        out: list[SkillMention] = []
        items: list[str] = []
        for line in text.split("\n"):
            if line.count(",") + line.count("|") + line.count("/") < 2:
                continue
            body = line.split(":", 1)[1] if ":" in line[:40] else line
            for it in re.split(r"[,|/;•]", body):
                it = it.strip(" .()-")
                if 2 <= len(it) <= 40 and len(it.split()) <= 4:
                    items.append(it)
        unresolved = []
        for it in items:
            key = re.sub(r"[^a-z0-9+#]", "", it.lower())
            canon = self._norm_alias.get(key)
            if canon and canon not in known:
                sd = SKILL_BY_NAME[canon]
                out.append(SkillMention(canon, sd.category, sd.kind, "required", "skills", it, "normalized", 0.9))
                known.add(canon)
            elif not canon and not find_skill_spans(it):
                unresolved.append(it)
        if unresolved and self.embedder is not None:
            vecs = self._skill_matrix()
            q = self.embedder.encode(unresolved)
            sims = q @ vecs.T
            for i, it in enumerate(unresolved):
                j = int(sims[i].argmax())
                score = float(sims[i, j])
                canon = SKILLS[j].name
                if score >= self.semantic_threshold and canon not in known:
                    sd = SKILL_BY_NAME[canon]
                    out.append(SkillMention(canon, sd.category, sd.kind, "required", "skills", it, "semantic",
                                            round(score, 3)))
                    known.add(canon)
        return out

    def _skill_matrix(self):
        if self._skill_vectors is None:
            self._skill_vectors = self.embedder.encode([f"{s.name}: {s.desc}" for s in SKILLS])
        return self._skill_vectors

    # ---------------------------------------------- structured analysis
    def analyze(self, raw_text: str, semantic: bool = True) -> dict:
        text = clean_text(raw_text)
        mentions = self.extract(text, already_clean=True)
        if semantic:
            mentions += self._semantic_candidates(text, {m.skill for m in mentions})
        segs = segment(text)
        required = sorted([m for m in mentions if m.requirement == "required"], key=lambda m: m.skill)
        preferred = sorted([m for m in mentions if m.requirement == "preferred"], key=lambda m: m.skill)
        responsibilities = [ln.strip("- ") for sec, ln in segs if sec == "responsibilities"][:10]
        groups: dict[str, list[str]] = {"languages": [], "frameworks": [], "tools": [], "concepts": [], "soft": []}
        kind_map = {"language": "languages", "framework": "frameworks", "tool": "tools", "platform": "tools",
                    "concept": "concepts", "soft": "soft"}
        for m in mentions:
            groups[kind_map[m.kind]].append(m.skill)
        return {
            "skills": [asdict(m) for m in mentions],
            "required_skills": [m.skill for m in required],
            "preferred_skills": [m.skill for m in preferred],
            "skill_groups": {k: sorted(set(v)) for k, v in groups.items()},
            "experience": extract_experience(text),
            "education": extract_education(text),
            "responsibilities": responsibilities,
            "entities": self.entities(text),
            "tokens": self.token_count(text),
            "nlp_backend": self.spacy_model or "regex",
        }

    def entities(self, text: str) -> list[dict]:
        if self.nlp is None or "ner" not in self.nlp.pipe_names:
            return []
        doc = self.nlp(text[:20000])
        seen, ents = set(), []
        for e in doc.ents:
            if e.label_ in ("ORG", "GPE", "DATE", "MONEY", "PRODUCT", "NORP") and (e.text, e.label_) not in seen:
                seen.add((e.text, e.label_))
                ents.append({"text": e.text, "label": e.label_})
        return ents[:40]

    def token_count(self, text: str) -> int:
        if self.nlp is not None:
            return len(self.nlp.tokenizer(text))
        return len(text.split())

    # --------------------------------------------------------- resumes
    def analyze_resume(self, raw_text: str) -> dict:
        base = self.analyze(raw_text, semantic=True)
        text = clean_text(raw_text)
        segs = segment(text)
        projects: list[dict] = []
        current = None
        for sec, line in segs:
            if sec != "projects":
                continue
            is_title = len(line) < 90 and not line.startswith("-") and not line.endswith(".")
            if is_title or current is None:
                current = {"title": line.strip("- "), "text": ""}
                projects.append(current)
            else:
                current["text"] += " " + line.strip("- ")
        for p in projects:
            p["skills"] = sorted({c[2] for c in find_skill_spans(p["title"] + " " + p["text"])})
            p["text"] = p["text"].strip()[:300]
        base["projects"] = projects[:8]
        exp_lines = "\n".join(line for sec, line in segs if sec == "experience")
        base["experience_years"] = estimate_resume_years(text, range_text=exp_lines or text)
        # every skill on a resume is something the candidate has: requirement is irrelevant
        for s in base["skills"]:
            s["requirement"] = "has"
        return base


def extract_experience(text: str) -> dict:
    best = None
    for sent in split_sentences(text):
        if not re.search(r"experience|exp\b|background", sent, re.I):
            continue
        for m in _EXPERIENCE.finditer(sent):
            lo = int(m.group(1))
            hi = int(m.group(2)) if m.group(2) else None
            if lo > 30:
                continue
            if best is None or lo > best["min_years"]:
                best = {"min_years": lo, "max_years": hi, "text": sent[:200]}
    return best or {"min_years": None, "max_years": None, "text": None}


def extract_education(text: str) -> list[dict]:
    out: dict[int, dict] = {}
    for sent in split_sentences(text):
        for level, pat in _DEGREE_PATTERNS:
            if pat.search(sent):
                if level == 1 and not re.search(r"degree in|graduate in|graduate degree", sent, re.I):
                    continue
                fm = _FIELD.search(sent)
                fields = []
                if fm:
                    fields = [f.strip() for f in re.split(r",|\bor\b|\band\b|&", fm.group(1)) if f.strip()]
                if level not in out:
                    out[level] = {"level": _DEGREE_LABEL[level], "fields": fields[:5], "text": sent[:200]}
                break
    return [out[k] for k in sorted(out, reverse=True)]


def estimate_resume_years(text: str, range_text: str | None = None) -> float | None:
    explicit = None
    m = re.search(r"(\d{1,2})\+?\s*(?:years?|yrs?)\s+of\s+(?:professional\s+|industry\s+|work\s+)?experience", text, re.I)
    if m:
        explicit = float(m.group(1))
    spans = []
    today = date.today()
    for m in _RANGE.finditer(range_text if range_text is not None else text):
        sm = _MONTH_IDX.get((m.group(1) or "jan")[:3].lower(), 1)
        sy = int(m.group(2))
        if m.group(5):
            ey, em = today.year, today.month
        else:
            ey = int(m.group(4))
            em = _MONTH_IDX.get((m.group(3) or "dec")[:3].lower(), 12)
        a, b = sy * 12 + sm, ey * 12 + em
        if 0 < b - a < 12 * 45:
            spans.append((a, b))
    total = 0
    if spans:
        spans.sort()
        cur_a, cur_b = spans[0]
        for a, b in spans[1:]:
            if a <= cur_b:
                cur_b = max(cur_b, b)
            else:
                total += cur_b - cur_a
                cur_a, cur_b = a, b
        total += cur_b - cur_a
    from_ranges = round(total / 12, 1) if total else None
    if explicit is not None:
        return explicit
    return from_ranges
