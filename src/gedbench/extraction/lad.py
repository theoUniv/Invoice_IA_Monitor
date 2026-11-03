"""Chaîne LAD/RAD « à gabarits », à la manière des produits des années 1990 (P2 §1.1).

- **Paramétrage** (`fit`) : pour chaque émetteur vu à l'entraînement, une « définition de
  facture ». Pour chaque champ, la définition retient le mot-clé d'ancrage (le libellé situé
  à gauche de la valeur, ou au-dessus pour les totaux en colonnes) et le décalage de la zone de
  valeur par rapport à ce mot-clé. C'est l'équivalent automatisé de l'opérateur qui désigne
  les champs à la souris sur des documents propres.
- **RAD** : identification de l'émetteur par ses identifiants (SIRET, n° de TVA) ou sa raison
  sociale. Émetteur non paramétré → document « non identifié », rien n'est extrait.
- **LAD** : lecture des mots dont le centre tombe dans la zone recalée sur le mot-clé.

Sur un émetteur jamais paramétré, la chaîne ne produit rien : c'est le premier verrou (P2 §1.1.3).
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from statistics import median

from rapidfuzz import fuzz

from gedbench.extraction.base import FIELDS, Extraction, Extractor, Page

A4_W_MM = 210.0
MARGIN_MM = 1.0


def _digits(s: str) -> str:
    return re.sub(r"\D", "", s)


def _mm(page: Page) -> list[tuple[str, float, float, float, float]]:
    k = A4_W_MM / page.width
    return [(w[0], w[2] * k, w[3] * k, w[4] * k, w[5] * k) for w in page.words]


def _same_line(a, b) -> bool:
    ca, cb = (a[2] + a[4]) / 2, (b[2] + b[4]) / 2
    return abs(ca - cb) < 0.5 * min(a[4] - a[2], b[4] - b[2])


def _anchor_for(words, box):
    """Mot-clé d'ancrage d'une valeur : jusqu'à 3 mots à gauche sur la même ligne, sinon au-dessus."""
    x0, y0, x1, y1 = box
    probe = ("", x0, y0, x1, y1)
    inside = [
        w
        for w in words
        if x0 - 0.3 <= (w[1] + w[3]) / 2 <= x1 + 0.3 and y0 - 0.3 <= (w[2] + w[4]) / 2 <= y1 + 0.3
    ]
    left = sorted(
        (
            w
            for w in words
            if w not in inside and _same_line(w, probe) and w[3] <= x0 + 0.3 and x0 - w[3] < 60
        ),
        key=lambda w: w[1],
    )
    run = []
    for w in reversed(left):  # suite contiguë de mots sans chiffre, lue de droite à gauche
        if re.search(r"\d|€|EUR", w[0]) or len(run) == 3 or (run and run[0][1] - w[3] > 6):
            break
        run.insert(0, w)
    if run:
        anchor = run
    else:
        above = [w for w in words if w[4] <= y0 + 0.3 and y0 - w[4] < 8 and w[1] < x1 and w[3] > x0]
        if not above:
            return None
        top = max(w[2] for w in above)
        anchor = sorted((w for w in above if abs(w[2] - top) < 1), key=lambda w: w[1])
    text = " ".join(w[0] for w in anchor)
    ax0, ay0 = min(w[1] for w in anchor), min(w[2] for w in anchor)
    ax1 = max(w[3] for w in anchor)
    return text, (x0 - ax1, y0 - ay0, x1 - ax1, y1 - ay0), (ax0, ay0)


def _find_phrase(words, phrase: str):
    """Occurrences de `phrase` (suite de mots sur une même ligne) : liste de (x0, y0, x1)."""
    toks = phrase.split()
    hits = []
    for w in words:
        if w[0] != toks[0]:
            continue
        seq = [w]
        for t in toks[1:]:
            cands = [v for v in words if v[0] == t and _same_line(v, seq[-1]) and 0 <= v[1] - seq[-1][3] < 6]
            if not cands:
                break
            seq.append(min(cands, key=lambda v: v[1]))
        if len(seq) == len(toks):
            hits.append((seq[0][1], min(v[2] for v in seq), seq[-1][3]))
    return hits


class LadTemplateExtractor(Extractor):
    name = "lad_gabarits"

    def __init__(self, referential: list[dict]):
        # Référentiel fournisseurs : ce que l'entreprise connaît de ses émetteurs habituels
        self.referential = {r["company_id"]: r for r in referential}
        self.definitions: dict[str, dict[str, dict]] = {}

    def fit(self, pages: list[Page], truths: list[dict]) -> LadTemplateExtractor:
        """`pages` : documents d'entraînement lus proprement (paramétrage sur originaux)."""
        by_doc = {p.doc_id: p for p in pages}
        samples: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
        for t in truths:
            page = by_doc.get(t["doc_id"])
            if page is None:
                continue
            words = _mm(page)
            boxes = json.loads(t["boxes"]) if isinstance(t["boxes"], str) else t["boxes"]
            for f, box in boxes.items():
                # Sans mot-clé exploitable (ex. raison sociale à côté du logo), la zone est absolue
                a = _anchor_for(words, box) or ("", tuple(box), (0.0, 0.0))
                samples[t["supplier_id"]][f].append(a)
        for sup, fields in samples.items():
            definition = {}
            for f, obs in fields.items():
                anchor = Counter(o[0] for o in obs).most_common(1)[0][0]
                kept = [o for o in obs if o[0] == anchor]
                definition[f] = {
                    "anchor": anchor,
                    "zone": [
                        min(o[1][0] for o in kept),
                        min(o[1][1] for o in kept),
                        max(o[1][2] for o in kept),
                        max(o[1][3] for o in kept),
                    ],
                    "anchor_y": median(o[2][1] for o in kept),
                }
            self.definitions[sup] = definition
        return self

    def identify(self, page: Page) -> str | None:
        """RAD : renvoie l'émetteur paramétré reconnu dans la page, ou None."""
        digits = _digits(page.text)
        head = "\n".join(page.text.split("\n")[:8])
        best, best_score = None, 0.0
        for sup_id in self.definitions:
            ref = self.referential[sup_id]
            if ref["siret"] in digits or ref["vat"][2:] in digits:
                return sup_id
            score = fuzz.partial_ratio(ref["name"], head)
            if score > best_score:
                best, best_score = sup_id, score
        return best if best_score >= 92 else None

    def extract(self, page: Page) -> Extraction:
        out = Extraction()
        sup = self.identify(page)
        if sup is None:
            return out  # document non identifié : renvoyé au vidéocodage
        words = _mm(page)
        for f in FIELDS:
            d = self.definitions[sup].get(f)
            if not d:
                continue
            if d["anchor"]:
                hits = _find_phrase(words, d["anchor"])
                if not hits:
                    continue
                _, ay0, ax1 = min(hits, key=lambda h: abs(h[1] - d["anchor_y"]))
            else:
                ay0 = ax1 = 0.0
            zx0, zy0, zx1, zy1 = d["zone"]
            # À gauche, la marge ne doit pas réintégrer le mot-clé lui-même (ex. « : »)
            left = zx0 - MARGIN_MM if zx0 <= 0 or not d["anchor"] else max(zx0 - MARGIN_MM, zx0 / 2)
            x0, y0, x1, y1 = ax1 + left, ay0 + zy0 - MARGIN_MM, ax1 + zx1 + MARGIN_MM, ay0 + zy1 + MARGIN_MM
            inside = [w for w in words if x0 <= (w[1] + w[3]) / 2 <= x1 and y0 <= (w[2] + w[4]) / 2 <= y1]
            inside.sort(key=lambda w: (round(w[2] / 2), w[1]))
            out.set(f, " ".join(w[0] for w in inside))
        return out
