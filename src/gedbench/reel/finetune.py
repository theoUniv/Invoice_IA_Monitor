"""Ajustement de CamemBERT et LiLT-InfoXLM sur les factures réelles, cinq champs du XML uniquement.

Étapes (`python -m gedbench.reel.finetune --json-logs <étape>`), toutes reprenables :
- `lire`     : toutes les pages de chaque facture, couche texte du PDF si présente, sinon Tesseract ;
- `preparer` : découpage par fournisseur et étiquetage faible (valeurs du XML cherchées dans les mots lus) ;
- `entrainer <camembert|lilt>` : mêmes hyperparamètres que sur SYNTH-FR, poids dans data/models/ ;
- `predire`  : jeux de réglage et de test, toutes les méthodes ;
- `rapport`  : reports/real_finetune/, agrégats seulement.

Confidentialité : lectures, prédictions et poids restent dans data/ (ignoré par git) ; ni les
journaux ni le rapport ne contiennent de valeur, de nom ou de nom de fichier.
"""

from __future__ import annotations

import gc
import hashlib
import importlib.util
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = os.environ["TRANSFORMERS_OFFLINE"] = "1"

import numpy as np

from gedbench import logs
from gedbench.config import ROOT, load_config
from gedbench.evaluation.normalize import AMOUNT_FIELDS, normalize
from gedbench.extraction.base import Page
from gedbench.extraction.token_clf import TokenClassifierExtractor, order_words
from gedbench.logs import get_logger

log = get_logger(__name__)

_spec = importlib.util.spec_from_file_location("vraies_factures", ROOT / "scripts" / "vraies_factures.py")
vf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vf)

CHAMPS = vf.CHAMPS
SOURCE = ROOT / vf.SORTIE
TRAVAIL = SOURCE / "finetune"
GRAINE = 20261215
IGNORE = "IGN"  # autre occurrence d'une valeur attendue : ni cible ni contre-exemple
MIN_CARACTERES = 200  # même critère de couche texte que l'essai de la section 3.8
ARCHS = ("camembert", "lilt")


# --------------------------------------------------------------------------- 1. lecture
def _lire_facture(args: tuple[str, str]) -> tuple[str, dict]:
    """Toutes les pages d'une facture. Renvoie des comptes seulement ; les mots vont sur le disque."""
    ident, pdf_path = args
    import pdfplumber
    import pypdfium2 as pdfium

    from gedbench.ocr.base import OcrResult, Word
    from gedbench.ocr.engines import get_engine
    from gedbench.preprocessing.binarize import binarize

    t0, pages = time.perf_counter(), []
    doc = pdfium.PdfDocument(pdf_path)
    plumb = pdfplumber.open(pdf_path)
    try:
        for k in range(len(doc)):
            res, source = None, "texte"
            if doc[k].get_textpage().count_chars() >= MIN_CARACTERES:
                p, s = plumb.pages[k], 300 / 72
                words = [
                    Word(w["text"], 1.0, w["x0"] * s, w["top"] * s, w["x1"] * s, w["bottom"] * s)
                    for w in p.extract_words(keep_blank_chars=False, use_text_flow=False)
                ]
                if words and not any("(cid:" in w.text for w in words):
                    res = OcrResult(words, int(p.width * s), int(p.height * s))
            if res is None:
                source, page = "tesseract", doc[k]
                dpi = 300
                cote = max(page.get_size()) * dpi / 72
                if cote > 5000:  # page hors format : résolution réduite, comme dans l'essai 3.8
                    dpi = int(dpi * 5000 / cote)
                img = page.render(scale=dpi / 72, grayscale=True).to_numpy()
                img = np.ascontiguousarray(img[..., 0] if img.ndim == 3 else img)
                res = get_engine("tesseract").read(binarize(img, "sauvola", dpi=300))
            mots = [[w.text, round(w.conf, 4), w.x0, w.y0, w.x1, w.y1] for w in res.words]
            pages.append(
                {"source": source, "largeur": max(res.width, 1), "hauteur": max(res.height, 1), "mots": mots}
            )
    finally:
        plumb.close()
        doc.close()
    cible = TRAVAIL / "lectures" / f"{ident}.json"
    tmp = cible.with_suffix(".tmp")
    tmp.write_text(json.dumps({"pages": pages}, ensure_ascii=False), encoding="utf-8")
    tmp.rename(cible)
    return ident, dict(Counter(p["source"] for p in pages)) | {"secondes": time.perf_counter() - t0}


def lire() -> None:
    (TRAVAIL / "lectures").mkdir(parents=True, exist_ok=True)
    os.chmod(TRAVAIL, 0o700)
    docs = [d for d in vf.inventaire(SOURCE) if not d["avoir"]]
    reste = [d for d in docs if not (TRAVAIL / "lectures" / f"{d['id']}.json").exists()]
    log.info("reel.lecture.debut", factures=len(docs), a_lire=len(reste))
    total, t0 = Counter(), time.perf_counter()
    with ProcessPoolExecutor(4) as ex:
        for k, (_, c) in enumerate(ex.map(_lire_facture, [(d["id"], d["pdf"]) for d in reste]), 1):
            total.update({s: n for s, n in c.items() if s != "secondes"})
            if k % 25 == 0 or k == len(reste):
                s = (time.perf_counter() - t0) / k
                reste_min = round(s * (len(reste) - k) / 60, 1)
                log.info(
                    "reel.lecture",
                    fait=k,
                    sur=len(reste),
                    **total,
                    reste_min=reste_min,
                )


def charger(ident: str) -> list[Page]:
    brut = json.loads((TRAVAIL / "lectures" / f"{ident}.json").read_text(encoding="utf-8"))
    pages = []
    for p in brut["pages"]:
        page = Page(ident, "", order_words(p["mots"]), p["largeur"], p["hauteur"])
        page.text = _texte(page.words)
        pages.append(page)
    return pages


def _texte(words: list[list]) -> str:
    """Texte ligne par ligne, même regroupement que `ocr.base.reading_order`."""
    from gedbench.ocr.base import Word, reading_order

    return reading_order([Word(*w) for w in words])


# --------------------------------------------------------------------------- 2. étiquetage faible
_DECIMALES = re.compile(r"\d[.,]\d{2}(?!\d)")
LIBELLES = {
    "invoice_number": re.compile(r"factur|invoice|num[ée]ro|n[°ºo]|r[ée]f|pi[èe]ce", re.I),
    "issue_date": re.compile(r"date|[ée]mis|factur|\ble\b|\bdu\b", re.I),
    "total_ht": re.compile(r"h\.?\s?t\b|hors\s*tax|\bbase\b|\bnet\b", re.I),
    "total_tva": re.compile(r"t\.?\s?v\.?\s?a|\btaxes?\b|\bvat\b", re.I),
    "total_ttc": re.compile(r"t\.?\s?t\.?\s?c|[àa]\s*payer|toutes\s*tax|\btotal\b|\bsolde\b", re.I),
}
FORT = {
    "total_ht": re.compile(r"total|montant|net", re.I),
    "total_tva": re.compile(r"total|montant", re.I),
    "total_ttc": re.compile(r"t\.?\s?t\.?\s?c|[àa]\s*payer", re.I),
    "invoice_number": re.compile(r"factur|invoice", re.I),
    "issue_date": re.compile(r"factur|[ée]mis", re.I),
}
MAX_MOTS = {"invoice_number": 4, "issue_date": 3, "total_ht": 4, "total_tva": 4, "total_ttc": 4}


def occurrences(page: Page, champ: str, attendu) -> list[list[int]]:
    """Empans minimaux de mots voisins dont la valeur normalisée est la valeur du XML."""
    words, out = page.words, []
    for a in range(len(words)):
        for b in range(a, min(len(words), a + MAX_MOTS[champ])):
            if b > a:
                h = max(words[b][5] - words[b][3], 1)
                ecart, dy = words[b][2] - words[b - 1][4], abs(words[b][3] - words[b - 1][3])
                if dy > h or ecart > 2 * h or ecart < -h:
                    break  # autre ligne ou autre colonne
            texte = " ".join(w[0] for w in words[a : b + 1])
            if champ in AMOUNT_FIELDS and not _DECIMALES.search(texte):
                continue
            if normalize(champ, texte) == attendu:
                # Un empan plus court terminant au même mot est préféré (« € 12,00 » → « 12,00 »)
                out = [s for s in out if s[-1] != b]
                out.append(list(range(a, b + 1)))
                break
    return out


def _contexte(page: Page, empan: list[int]) -> tuple[str, str]:
    """Mots à gauche sur la même ligne, et mots juste au-dessus dans la même colonne."""
    x0, y0 = page.words[empan[0]][2], page.words[empan[0]][3]
    x1, y1 = page.words[empan[-1]][4], page.words[empan[-1]][5]
    h = max(y1 - y0, 1)
    gauche, dessus = [], []
    for w in page.words:
        cy = (w[3] + w[5]) / 2
        if y0 - 0.3 * h <= cy <= y1 + 0.3 * h and w[4] <= x0 + 1:
            gauche.append(w)
        elif y0 - 5 * h <= cy < y0 and w[2] < x1 + 2 * h and w[4] > x0 - 2 * h:
            dessus.append(w)
    gauche = sorted(gauche, key=lambda w: w[2])[-6:]
    return " ".join(w[0] for w in gauche), " ".join(w[0] for w in dessus)


def etiqueter(pages: list[Page], verite: dict) -> tuple[list[list[str]], dict[str, bool]]:
    """Étiquettes BIO par page. Une seule occurrence par champ, celle que son libellé désigne le mieux ;
    les autres occurrences de la même valeur sont ignorées par la perte."""
    labels = [["O"] * len(p.words) for p in pages]
    trouve, choix, autres = {}, [], []
    for champ in CHAMPS:
        cands = []
        for k, page in enumerate(pages):
            for s in occurrences(page, champ, verite[champ]):
                g, d = _contexte(page, s)
                score = 4 * bool(LIBELLES[champ].search(g)) + 2 * bool(LIBELLES[champ].search(d))
                score += 2 * bool(FORT[champ].search(g)) + bool(FORT[champ].search(d))
                if champ in AMOUNT_FIELDS:
                    for autre in AMOUNT_FIELDS - {champ}:  # libellé d'un autre total sur la même ligne
                        if FORT.get(autre) and LIBELLES[autre].search(g) and not LIBELLES[champ].search(g):
                            score -= 3
                            break
                # À égalité : totaux en bas de document, numéro et date en haut
                rang = (k, s[0]) if champ in AMOUNT_FIELDS else (-k, -s[0])
                cands.append((score, rang, k, s))
        cands.sort(reverse=True)
        # Un montant nul figure partout : sans libellé, il ne désigne pas la TVA
        if verite[champ] == 0:
            cands = [c for c in cands if c[0] >= 2]
        trouve[champ] = bool(cands)
        choix.append((champ, cands))
        autres += [(c[2], c[3]) for c in cands]
    for k, s in autres:
        for i in s:
            labels[k][i] = IGNORE
    pris: set[tuple[int, int]] = set()
    for champ, cands in choix:
        for _, _, k, s in cands:
            if any((k, i) in pris for i in s):
                continue  # HT = TTC sans TVA : deux champs, deux occurrences distinctes si possible
            for n, i in enumerate(s):
                labels[k][i] = ("B-" if n == 0 else "I-") + champ
                pris.add((k, i))
            break
    return labels, trouve


# --------------------------------------------------------------------------- découpage
_SIREN = re.compile(r"(?<!\d)(\d{3})\s?(\d{3})\s?(\d{3})(?:\s?\d{5})?(?!\d)")


def _groupes(docs: list[dict], pages: dict[str, list[Page]]) -> tuple[dict[int, int], int]:
    """Fusionne les références fournisseur qui partagent un SIREN rare : un même émetteur saisi sous
    deux références ne doit pas se retrouver des deux côtés du découpage."""
    from gedbench.validation.rules import luhn_valid

    refs = defaultdict(set)
    for d in docs:
        for p in pages[d["id"]]:
            for m in _SIREN.finditer(p.text):
                s = "".join(m.groups())
                if luhn_valid(s) and s != "000000000":
                    refs[s].add(d["fournisseur"])
    parent = {d["fournisseur"]: d["fournisseur"] for d in docs}

    def racine(x):
        while parent[x] != x:
            x = parent[x]
        return x

    fusions = 0
    for fs in refs.values():
        if 2 <= len(fs) <= 3:  # au-delà : SIREN du client ou d'un tiers (banque, affactureur)
            a, *reste = sorted(fs)
            for b in reste:
                if racine(a) != racine(b):
                    parent[racine(b)] = racine(a)
                    fusions += 1
    return {f: racine(f) for f in parent}, fusions


def preparer() -> None:
    docs = [d for d in vf.inventaire(SOURCE) if not d["avoir"]]
    pages = {d["id"]: charger(d["id"]) for d in docs}
    groupe, fusions = _groupes(docs, pages)
    ordre = np.random.default_rng(GRAINE).permutation(sorted(set(groupe.values())))
    n = len(ordre)
    role = {
        int(g): ("train" if i < 0.6 * n else "reglage" if i < 0.8 * n else "test")
        for i, g in enumerate(ordre)
    }
    lignes, trouves = [], defaultdict(list)
    for d in docs:
        r = role[groupe[d["fournisseur"]]]
        labels, trouve = etiqueter(pages[d["id"]], d["verite"])
        trouves[r].append([trouve[c] for c in CHAMPS])
        lignes.append(
            {
                "id": d["id"],
                "role": r,
                "fournisseur": groupe[d["fournisseur"]],
                "pages": d["pages"],
                "verite": d["verite"],
                "trouve": trouve,
                "labels": labels if r == "train" else None,
            }
        )
    (TRAVAIL / "jeu.json").write_text(json.dumps(lignes, ensure_ascii=False), encoding="utf-8")
    for r, t in trouves.items():
        t = np.array(t)
        log.info(
            "reel.etiquetage",
            jeu=r,
            factures=len(t),
            fournisseurs=len({x["fournisseur"] for x in lignes if x["role"] == r}),
            au_moins_un=round(float(t.any(1).mean()), 4),
            les_cinq=round(float(t.all(1).mean()), 4),
            **{c: round(float(v), 4) for c, v in zip(CHAMPS, t.mean(0), strict=True)},
        )
    log.info("reel.fusion_fournisseurs", fusions=fusions)


def jeu() -> list[dict]:
    return json.loads((TRAVAIL / "jeu.json").read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- 3. entraînement
def extracteur(cfg, arch: str, reel: bool) -> TokenClassifierExtractor:
    tc = cfg["extraction"]["token_clf"]
    tc = tc | tc.get("overrides", {}).get(arch, {})
    ext = TokenClassifierExtractor(
        arch,
        model_dir=cfg.path("data") / "models" / f"{arch}-{'reel5' if reel else 'random'}",
        epochs=tc["epochs"],
        batch_size=tc["batch_size"],
        grad_accum=tc["grad_accum"],
        freeze_word_embeddings=tc.get("freeze_word_embeddings", False),
        lr=tc["lr"],
        seed=GRAINE if reel else cfg.seed,
        **({"fields": CHAMPS} if reel else {}),
    )
    return ext


def entrainer(arch: str) -> None:
    cfg = load_config()
    ext = extracteur(cfg, arch, reel=True)
    if (TRAVAIL / f"entraine_{arch}.json").exists():
        log.info("reel.entrainement.deja_fait", arch=arch)
        return
    pages, truths, labels, docs = [], [], [], 0
    for d in jeu():
        if d["role"] != "train" or not any(d["trouve"].values()):
            continue
        docs += 1
        for page, lab in zip(charger(d["id"]), d["labels"], strict=True):
            if not page.words:
                continue
            pages.append(page)
            labels.append(lab)
            truths.append({c: (1 if any(x.endswith(c) for x in lab) else None) for c in CHAMPS})
    log.info("reel.entrainement.debut", arch=arch, factures=docs, pages=len(pages), epoques=ext.epochs)
    charge = ext._load

    def _load(checkpoint):
        charge(checkpoint)  # le modèle est créé sans l'étiquette ignorée
        ext.label2id = ext.label2id | {IGNORE: -100}  # même valeur que les sous-mots ignorés par la perte

    ext._load = _load
    t0 = time.perf_counter()
    ext.fit(pages, truths, labels=labels)
    (TRAVAIL / f"entraine_{arch}.json").write_text(
        json.dumps({"factures": docs, "pages": len(pages), "secondes": time.perf_counter() - t0})
    )
    log.info("reel.entrainement.fin", arch=arch, minutes=round((time.perf_counter() - t0) / 60, 1))


# --------------------------------------------------------------------------- 4. prédictions
def extraire_document(ext: TokenClassifierExtractor, pages: list[Page]) -> dict:
    """Décodage d'`extract` page par page ; pour chaque champ, la page la plus confiante l'emporte."""
    valeurs, conf, ocr = {}, {}, {}
    for page in pages:
        if not page.words:
            continue
        r = ext.extract(page)
        for c in CHAMPS:
            if r.values.get(c) is not None and r.confidence[c] > conf.get(c, 0.0):
                valeurs[c], conf[c], ocr[c] = r.values[c], r.confidence[c], r.ocr_confidence[c]
    return _ligne(valeurs, conf, ocr)


def _ligne(valeurs: dict, conf: dict, ocr: dict) -> dict:
    return {
        "valeurs": {c: valeurs.get(c) for c in CHAMPS},
        "conf": [float(conf.get(c) or 0.0) for c in CHAMPS],
        "ocr": [float(ocr.get(c) or 0.0) for c in CHAMPS],
    }


def predire() -> None:
    from gedbench.extraction.invoicer import InvoicerGold
    from gedbench.extraction.rules import RulesExtractor

    cfg = load_config()
    docs = [d for d in jeu() if d["role"] != "train"]
    pages = {d["id"]: charger(d["id"]) for d in docs}
    methodes = ["invoicer", "rules"] + [f"{a}_{v}" for v in ("synth", "reel") for a in ARCHS]
    for m in methodes:
        cible = TRAVAIL / f"predictions_{m}.json"
        if cible.exists():
            continue
        t0 = time.perf_counter()
        if m in ("invoicer", "rules"):
            base = InvoicerGold() if m == "invoicer" else RulesExtractor()

            def fn(ps, base=base):
                tous = [w for p in ps for w in p.words]
                r = base.extract(Page(ps[0].doc_id, "\n".join(p.text for p in ps), tous))
                return _ligne(r.values, r.confidence, r.ocr_confidence)
        else:
            arch, version = m.split("_")
            ext = extracteur(cfg, arch, reel=version == "reel").load()

            def fn(ps, ext=ext):
                return extraire_document(ext, ps)

        out = {}
        for k, d in enumerate(docs, 1):
            out[d["id"]] = fn(pages[d["id"]])
            if k % 100 == 0:
                log.info("reel.prediction", methode=m, fait=k, sur=len(docs))
        tmp = cible.with_suffix(".tmp")
        tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        tmp.rename(cible)
        log.info("reel.prediction.fin", methode=m, secondes=round(time.perf_counter() - t0, 1))
        if m not in ("invoicer", "rules"):
            import torch

            del ext, fn
            gc.collect()
            if torch.backends.mps.is_available():
                torch.mps.empty_cache()


def main(argv: list[str]) -> None:
    args = [a for a in argv if a != "--json-logs"]
    logs.configure(json_output="--json-logs" in argv)
    etape, reste = args[0], args[1:]
    if etape == "rapport":
        from gedbench.reel.report import ecrire

        ecrire()
    else:
        {"lire": lire, "preparer": preparer, "entrainer": entrainer, "predire": predire}[etape](*reste)


def empreinte(chemin: Path) -> str:
    return hashlib.sha256(chemin.read_bytes()).hexdigest()[:12]


if __name__ == "__main__":
    main(sys.argv[1:])
