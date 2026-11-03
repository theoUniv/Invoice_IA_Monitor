"""Interface commune des moteurs de lecture.

Un moteur renvoie une liste de mots avec boîte (en pixels de l'image d'entrée) et confiance
dans [0, 1]. Le texte plein est reconstruit par `reading_order`, la même fonction pour tous
les moteurs et pour la référence, afin que le CER mesure la lecture et non l'ordre des blocs.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Word:
    text: str
    conf: float
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass
class OcrResult:
    words: list[Word] = field(default_factory=list)
    width: int = 0
    height: int = 0

    @property
    def text(self) -> str:
        return reading_order(self.words)


def reading_order(words: list[Word]) -> str:
    """Regroupe les mots en lignes (chevauchement vertical) puis les trie de gauche à droite."""
    if not words:
        return ""
    ws = sorted(words, key=lambda w: (w.y0 + w.y1) / 2)
    lines: list[list[Word]] = []
    for w in ws:
        cy, h = (w.y0 + w.y1) / 2, max(w.y1 - w.y0, 1)
        if lines:
            ref = lines[-1]
            ry = np.mean([(r.y0 + r.y1) / 2 for r in ref])
            rh = np.mean([max(r.y1 - r.y0, 1) for r in ref])
            if abs(cy - ry) < 0.5 * min(h, rh):
                ref.append(w)
                continue
        lines.append([w])
    return "\n".join(" ".join(w.text for w in sorted(line, key=lambda w: w.x0)) for line in lines)


class Engine:
    name: str = "base"

    def read(self, img: np.ndarray) -> OcrResult:  # pragma: no cover - interface
        raise NotImplementedError
