"""Extraction par étiquetage de séquences appris (famille 2 de la P2 §1.2.1, et §1.2.2).

Deux variantes partagent ce code, seule l'entrée change :
- `camembert` : texte seul (CamemBERT-base), aveugle à la géométrie ;
- `lilt`      : texte + position (LiLT, encodeur de mise en page de 6,1 M de paramètres couplé
                à InfoXLM, multilingue), la « position comme variable apprise ».

Étiquetage BIO des mots OCR à partir de la vérité terrain (valeurs imprimées et boîtes),
fenêtres glissantes pour les pages longues, décodage par champ en prenant l'empan de plus
forte probabilité moyenne. La confiance d'un champ est cette probabilité moyenne : c'est elle
que la calibration (L5) examine.
"""

from __future__ import annotations

import json
import math
import re
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from rapidfuzz import fuzz

from gedbench.extraction.base import FIELDS, Extraction, Extractor, Page
from gedbench.logs import get_logger

log = get_logger(__name__)

LABELS = ["O"] + [f"{p}-{f}" for f in FIELDS for p in ("B", "I")]
LABEL2ID = {label: i for i, label in enumerate(LABELS)}
A4_W_MM, A4_H_MM = 210.0, 297.0

MODELS = {
    "camembert": {"checkpoint": "almanach/camembert-base", "layout": False},
    # Le tokenizer fourni avec LiLT (LayoutXLM) exige les boîtes en entrée ; InfoXLM partageant le
    # vocabulaire de XLM-RoBERTa, on tokenise avec ce dernier et on aligne les boîtes nous-mêmes.
    # Témoin sans mise en page pour les documents anglais (FATURA) : même vocabulaire que LiLT-InfoXLM
    "xlmr": {"checkpoint": "FacebookAI/xlm-roberta-base", "layout": False},
    "lilt": {
        "checkpoint": "SCUT-DLVCLab/lilt-infoxlm-base",
        "tokenizer": "FacebookAI/xlm-roberta-base",
        "layout": True,
    },
}


def _flat(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).replace(" ", " ")).strip()


def order_words(words: list[list]) -> list[list]:
    """Ordre de lecture : regroupement en lignes puis tri horizontal (comme `ocr.base.reading_order`)."""
    ws = sorted(words, key=lambda w: (w[3] + w[5]) / 2)
    lines: list[list[list]] = []
    for w in ws:
        cy, h = (w[3] + w[5]) / 2, max(w[5] - w[3], 1)
        if lines:
            ref = lines[-1]
            ry = np.mean([(r[3] + r[5]) / 2 for r in ref])
            rh = np.mean([max(r[5] - r[3], 1) for r in ref])
            if abs(cy - ry) < 0.5 * min(h, rh):
                ref.append(w)
                continue
        lines.append([w])
    return [w for line in lines for w in sorted(line, key=lambda w: w[2])]


def bio_labels(page: Page, printed: dict, boxes: dict, tolerance_mm: float = 5.0) -> list[str]:
    """Étiquettes BIO des mots de `page` (supposés déjà ordonnés)."""
    labels = ["O"] * len(page.words)
    px_per_mm = page.width / A4_W_MM
    for f in FIELDS:
        target, box = _flat(printed[f]), boxes.get(f)
        if not box:
            continue
        x0, y0, x1, y1 = (
            (v - tolerance_mm if i < 2 else v + tolerance_mm) * px_per_mm for i, v in enumerate(box)
        )
        cand = [
            i
            for i, w in enumerate(page.words)
            if x0 <= (w[2] + w[4]) / 2 <= x1 and y0 <= (w[3] + w[5]) / 2 <= y1 and labels[i] == "O"
        ]
        best, best_score = None, 0.0
        n_tok = len(target.split())
        for a in range(len(cand)):
            for b in range(a, min(len(cand), a + n_tok + 2)):
                span = cand[a : b + 1]
                if any(span[k + 1] != span[k] + 1 for k in range(len(span) - 1)):
                    break  # empan non contigu dans l'ordre de lecture
                score = fuzz.ratio(" ".join(page.words[i][0] for i in span), target)
                if score > best_score:
                    best, best_score = span, score
        if best and best_score >= 70:
            for k, i in enumerate(best):
                labels[i] = ("B-" if k == 0 else "I-") + f
    return labels


@dataclass
class Window:
    word_ids: list[int]


def windows(
    n_words: int, subtokens_per_word: list[int], max_tokens: int = 500, overlap: int = 40
) -> list[Window]:
    out, start = [], 0
    while start < n_words:
        total, end = 0, start
        while end < n_words and total + subtokens_per_word[end] <= max_tokens:
            total += subtokens_per_word[end]
            end += 1
        end = max(end, start + 1)
        out.append(Window(list(range(start, end))))
        if end >= n_words:
            break
        start = max(end - overlap, start + 1)
    return out


class TokenClassifierExtractor(Extractor):
    def __init__(
        self,
        arch: str,
        model_dir: str | Path | None = None,
        device: str | None = None,
        epochs: int = 4,
        batch_size: int = 4,
        grad_accum: int = 2,
        freeze_word_embeddings: bool = False,
        lr: float = 5e-5,
        seed: int = 0,
        fields: tuple[str, ...] = FIELDS,
        absent_confidence: bool = False,
    ):
        self.arch, self.spec = arch, MODELS[arch]
        # Jeu de champs propre à chaque corpus (FATURA n'a ni SIRET ni TVA)
        self.fields = tuple(fields)
        self.labels = ["O"] + [f"{p}-{f}" for f in self.fields for p in ("B", "I")]
        self.label2id = {label: i for i, label in enumerate(self.labels)}
        # Si vrai, un champ non trouvé reçoit la confiance « absent » 1 - max P(B-champ) : utile quand
        # l'absence est une réponse juste (gabarits sans ce champ)
        self.absent_confidence = absent_confidence
        self.name = arch
        self.model_dir = Path(model_dir) if model_dir else None
        self.grad_accum = grad_accum
        self.freeze_word_embeddings = freeze_word_embeddings
        self.epochs, self.batch_size, self.lr, self.seed = epochs, batch_size, lr, seed
        import torch

        self.device = device or ("mps" if torch.backends.mps.is_available() else "cpu")
        self.tokenizer = self.model = None

    # ---------------------------------------------------------------- encodage
    def _load(self, checkpoint: str | Path):
        from transformers import AutoModelForTokenClassification, AutoTokenizer

        self.tokenizer = AutoTokenizer.from_pretrained(
            self.spec.get("tokenizer", checkpoint) if checkpoint == self.spec["checkpoint"] else checkpoint
        )
        self.model = AutoModelForTokenClassification.from_pretrained(
            checkpoint,
            num_labels=len(self.labels),
            id2label=dict(enumerate(self.labels)),
            label2id=self.label2id,
        ).to(self.device)

    def _encode(self, page: Page, labels: list[str] | None):
        words = [w[0] for w in page.words]
        sub = [max(1, len(self.tokenizer.tokenize(w))) for w in words]
        feats = []
        for win in windows(len(words), sub):
            ws = [words[i] for i in win.word_ids]
            enc = self.tokenizer(ws, is_split_into_words=True, truncation=True, max_length=512)
            word_idx = enc.word_ids()
            item = {
                "input_ids": enc["input_ids"],
                "attention_mask": enc["attention_mask"],
                "word_ids": [None if j is None else win.word_ids[j] for j in word_idx],
            }
            if self.spec["layout"]:
                bbox = []
                for j in word_idx:
                    if j is None:
                        bbox.append([0, 0, 0, 0])
                    else:
                        w = page.words[win.word_ids[j]]
                        bbox.append(
                            [
                                min(
                                    1000,
                                    max(0, int(1000 * w[k] / (page.width if k % 2 == 0 else page.height))),
                                )
                                for k in (2, 3, 4, 5)
                            ]
                        )
                item["bbox"] = bbox
            if labels is not None:
                prev, lab = None, []
                for j in word_idx:
                    lab.append(-100 if j is None or j == prev else self.label2id[labels[win.word_ids[j]]])
                    prev = j
                item["labels"] = lab
            feats.append(item)
        return feats

    def _collate(self, batch):
        import torch

        n = max(len(b["input_ids"]) for b in batch)
        pad = self.tokenizer.pad_token_id
        out = {
            "input_ids": torch.tensor([b["input_ids"] + [pad] * (n - len(b["input_ids"])) for b in batch]),
            "attention_mask": torch.tensor(
                [b["attention_mask"] + [0] * (n - len(b["attention_mask"])) for b in batch]
            ),
        }
        if self.spec["layout"]:
            out["bbox"] = torch.tensor([b["bbox"] + [[0, 0, 0, 0]] * (n - len(b["bbox"])) for b in batch])
        if "labels" in batch[0]:
            out["labels"] = torch.tensor([b["labels"] + [-100] * (n - len(b["labels"])) for b in batch])
        return out

    # ---------------------------------------------------------------- entraînement
    def fit(
        self, pages: list[Page], truths: list[dict], labels: list[list[str]] | None = None
    ) -> TokenClassifierExtractor:
        import torch
        from torch.utils.data import DataLoader
        from transformers import get_linear_schedule_with_warmup

        torch.manual_seed(self.seed)
        self._load(self.spec["checkpoint"])
        feats, matched, total = [], 0, 0
        for k, (page, t) in enumerate(zip(pages, truths, strict=True)):
            if labels is None:
                page.words = order_words(page.words)
                lab = bio_labels(page, json.loads(t["printed"]), json.loads(t["boxes"]))
                total += len(self.fields)
            else:  # étiquettes fournies par l'appelant, mots déjà ordonnés
                lab = labels[k]
                total += sum(v is not None for v in t.values())
            matched += len({x[2:] for x in lab if x != "O"})
            feats += self._encode(page, lab)
        log.info(
            "token_clf.labels", arch=self.arch, windows=len(feats), field_match_rate=round(matched / total, 4)
        )
        loader = DataLoader(
            feats,
            batch_size=self.batch_size,
            shuffle=True,
            collate_fn=self._collate,
            generator=torch.Generator().manual_seed(self.seed),
        )
        if self.freeze_word_embeddings:
            # Vocabulaire de 250 k mots : ~190 M de paramètres dont gradients et états d'Adam saturent 16 Go
            self.model.get_input_embeddings().requires_grad_(False)
        trainable = [p for p in self.model.parameters() if p.requires_grad]
        opt = torch.optim.AdamW(trainable, lr=self.lr, weight_decay=0.01)
        steps = self.epochs * math.ceil(len(feats) / (self.batch_size * self.grad_accum))
        sched = get_linear_schedule_with_warmup(opt, int(0.1 * steps), steps)
        self.model.train()
        for epoch in range(self.epochs):
            losses = []
            t0 = time.perf_counter()
            for i, batch in enumerate(loader, 1):
                batch = {k: v.to(self.device) for k, v in batch.items()}
                loss = self.model(**batch).loss
                (loss / self.grad_accum).backward()
                losses.append(loss.item())
                # Lots réduits + accumulation : même lot effectif, empreinte mémoire divisée (portable 16 Go)
                if i % self.grad_accum == 0 or i == len(loader):
                    torch.nn.utils.clip_grad_norm_(trainable, 1.0)
                    opt.step()
                    sched.step()
                    opt.zero_grad()
                if i % 50 == 0:
                    if self.device == "mps":
                        torch.mps.empty_cache()
                    log.info(
                        "token_clf.step",
                        arch=self.arch,
                        epoch=epoch + 1,
                        batch=i,
                        of=len(loader),
                        seconds=round(time.perf_counter() - t0, 1),
                    )
            log.info(
                "token_clf.epoch", arch=self.arch, epoch=epoch + 1, loss=round(float(np.mean(losses)), 4)
            )
        self.model.eval()
        if self.model_dir:
            self.model_dir.mkdir(parents=True, exist_ok=True)
            self.model.save_pretrained(self.model_dir)
            self.tokenizer.save_pretrained(self.model_dir)
        return self

    def load(self) -> TokenClassifierExtractor:
        self._load(self.model_dir)
        self.model.eval()
        return self

    # ---------------------------------------------------------------- inférence
    def word_probs(self, page: Page) -> np.ndarray:
        import torch

        probs = np.zeros((len(page.words), len(self.labels)))
        counts = np.zeros(len(page.words))
        feats = self._encode(page, None)
        with torch.no_grad():
            for k in range(0, len(feats), self.batch_size):
                chunk = feats[k : k + self.batch_size]
                batch = {key: v.to(self.device) for key, v in self._collate(chunk).items()}
                p = torch.softmax(self.model(**batch).logits.float(), dim=-1).cpu().numpy()
                for b, item in enumerate(chunk):
                    prev = None
                    for j, wid in enumerate(item["word_ids"]):
                        if wid is not None and wid != prev:
                            probs[wid] += p[b, j]
                            counts[wid] += 1
                        prev = wid
        return probs / np.maximum(counts, 1)[:, None]

    def extract(self, page: Page) -> Extraction:
        out = Extraction()
        if not page.words:
            return out
        page.words = order_words(page.words)
        probs = self.word_probs(page)
        pred = probs.argmax(axis=1)
        for f in self.fields:
            b, i = self.label2id[f"B-{f}"], self.label2id[f"I-{f}"]
            spans, cur = [], []
            for k, lab in enumerate(pred):
                if lab in (b, i) and (lab == i and cur or lab == b or not cur):
                    if lab == b and cur:
                        spans.append(cur)
                        cur = []
                    cur.append(k)
                else:
                    if cur:
                        spans.append(cur)
                    cur = []
            if cur:
                spans.append(cur)
            if not spans:
                if self.absent_confidence:
                    out.confidence[f] = float(1 - probs[:, b].max())
                continue
            scored = [(float(np.mean(probs[s, b] + probs[s, i])), s) for s in spans]
            conf, span = max(scored)
            out.set(f, " ".join(page.words[k][0] for k in span), conf, min(page.words[k][1] for k in span))
        return out
