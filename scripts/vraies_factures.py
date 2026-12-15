"""Chaîne figée face à de vraies factures (PDF + XML). Tout reste sur la machine.

Étapes, lancées à la main dans cet ordre :
  1. anonymiser <dossier>   copie les XML en remplaçant COMPANY et TARGET ; originaux seulement lus
     controler              montre les balises changées et les balises évaluées (à tout moment)
  2. evaluer --limite 20    essai court, donne la durée estimée
  3. evaluer                tout le jeu, reprend où il s'est arrêté
  4. rapport                écrit rapport_agrege.md, le seul fichier à transmettre

Aucun réentraînement, aucun seuil réglé sur ces factures : modèles du découpage « maquettes vues »,
réparation du numéro, combinaison des confiances et seuils réglés sur le jeu de test SYNTH-FR.

Confidentialité : ni l'écran ni le rapport ne montrent de valeur, de nom ou de nom de fichier. Les
résultats intermédiaires ne gardent que des vrai/faux et des confiances. Deux fichiers contiennent
des chemins d'origine et ne doivent pas sortir du Mac : correspondance.csv et a_verifier.csv.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

# Aucun accès réseau : les modèles sont déjà sur le disque
os.environ["HF_HUB_OFFLINE"] = os.environ["TRANSFORMERS_OFFLINE"] = "1"

SORTIE = Path("data/reel")
METHODES = ("invoicer", "rules", "camembert", "lilt")
NOMS = {
    "invoicer": "Invoicer, chaîne actuelle",
    "rules": "Règles généralistes",
    "camembert": "CamemBERT ajusté",
    "lilt": "LiLT-InfoXLM ajusté",
}
BALISES = {
    "invoice_number": "INVOICE_NUMBER",
    "issue_date": "INVOICE_DATE",
    "total_ht": "TOTAL_AMOUNT_EX_VAT",
    "total_tva": "TOTAL_AMOUNT_OF_VAT",
    "total_ttc": "TOTAL_AMOUNT_IN_VAT",
}
CHAMPS = tuple(BALISES)
# Lues sans être évaluées : regrouper par fournisseur, écarter les avoirs. Aucune autre balise n'est lue.
BALISES_TRI = ("SUPPLIER_REF", "INVOICE_TYPE", "DOC_ORIGINAL_INVOICE_NUM")
NOMS_CHAMPS = ("Numéro", "Date", "Total HT", "Montant de TVA", "Total TTC")
CIBLES = (0.95, 0.98)
GRAINE = 20261215


def nom_balise(e) -> str:
    return e.tag.split("}")[-1]


def lire_xml(chemin: Path) -> dict[str, str]:
    """Ne garde que les cinq balises évaluées et les trois balises de tri."""
    utiles = set(BALISES.values()) | set(BALISES_TRI)
    return {
        nom_balise(e): (e.text or "").strip()
        for e in ET.parse(chemin).getroot().iter()
        if nom_balise(e) in utiles
    }


# --------------------------------------------------------------------------- 1. anonymisation
def anonymiser(source: Path, sortie: Path, champs: list[str]) -> None:
    source, sortie = source.expanduser().resolve(), sortie.resolve()
    if not source.is_dir():
        sys.exit("Dossier source introuvable ou inaccessible.")
    if sortie == source or source in sortie.parents:
        sys.exit("La sortie doit être hors du dossier d'origine.")
    if (res := sortie / "resultats.jsonl").exists() and res.stat().st_size > 0:
        sys.exit("Une évaluation existe déjà dans la sortie : choisir un autre dossier avec --sortie.")
    xmls = sorted(p for p in source.rglob("*") if p.is_file() and p.suffix.lower() == ".xml")
    paires, vus, sans_pdf, doublons = [], set(), 0, 0
    for x in xmls:
        pdf = next((p for s in (".pdf", ".PDF") if (p := x.with_suffix(s)).exists()), None)
        if pdf is None:
            sans_pdf += 1
            continue
        h = hashlib.sha256(pdf.read_bytes()).hexdigest()
        if h in vus:
            doublons += 1
            continue
        vus.add(h)
        paires.append((x, pdf))
    # Ordre tiré au hasard : l'identifiant neutre ne dit rien du classement d'origine
    random.Random(GRAINE).shuffle(paires)

    (sortie / "xml").mkdir(parents=True, exist_ok=True)
    os.chmod(sortie, 0o700)
    table: dict[str, dict[str, str]] = {c: {} for c in champs}
    remplacees, restes, lignes = Counter(), Counter(), []
    for k, (x, pdf) in enumerate(paires, 1):
        ident = f"F{k:04d}"
        avant = hashlib.sha256(x.read_bytes()).hexdigest()
        arbre = ET.parse(x)
        originales = set()
        for e in arbre.iter():
            c, v = nom_balise(e), (e.text or "").strip()
            if c in table and v:
                originales.add(v)
                e.text = table[c].setdefault(v, f"{c}_{len(table[c]) + 1}")
                remplacees[c] += 1
        # La valeur remplacée se trouve-t-elle encore ailleurs ? (balises comptées, jamais la valeur)
        for e in arbre.iter():
            v = (e.text or "").strip().lower()
            if nom_balise(e) not in table and any(len(o) >= 4 and o.lower() in v for o in originales):
                restes[nom_balise(e)] += 1
        arbre.write(sortie / "xml" / f"{ident}.xml", encoding="utf-8", xml_declaration=True)
        if hashlib.sha256(x.read_bytes()).hexdigest() != avant:
            sys.exit("Un original a changé pendant la copie : arrêt.")
        lignes.append((ident, str(pdf), str(x)))
    with open(sortie / "correspondance.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(("id", "pdf", "xml"))
        w.writerows(lignes)
    os.chmod(sortie / "correspondance.csv", 0o600)

    print(
        f"{len(xmls)} XML lus, {sans_pdf} sans PDF, {doublons} doublons écartés, {len(paires)} copies écrites"
    )
    for c in champs:
        print(f"  {c} : {remplacees[c]} valeurs remplacées, {len(table[c])} pseudonymes distincts")
    if restes:
        print("Attention, une valeur remplacée apparaît encore dans d'autres balises (nombre de fichiers) :")
        for c, n in restes.most_common():
            print(f"  {c} : {n}")
    print("Les PDF ne sont ni copiés ni anonymisés : ils sont lus à leur place d'origine.")


# --------------------------------------------------------------------------- contrôle
def controler(sortie: Path) -> None:
    """Compare chaque copie à son original, balise par balise. Affiche des noms de balises et des nombres."""
    if not (sortie / "correspondance.csv").exists():
        sys.exit("Lancer d'abord l'étape « anonymiser ».")
    with open(sortie / "correspondance.csv", encoding="utf-8") as f:
        docs = list(csv.DictReader(f))
    changees, presentes, structure = Counter(), set(), 0
    for d in docs:
        avant = list(ET.parse(d["xml"]).getroot().iter())
        apres = list(ET.parse(sortie / "xml" / f"{d['id']}.xml").getroot().iter())
        if [(e.tag, e.attrib) for e in avant] != [(e.tag, e.attrib) for e in apres]:
            structure += 1
            continue
        presentes |= {nom_balise(e) for e in avant}
        for tag in {
            nom_balise(a)
            for a, b in zip(avant, apres, strict=True)
            if (a.text or "").strip() != (b.text or "").strip()
        }:
            changees[tag] += 1
    print(f"1. Anonymisation : {len(docs)} copies comparées à leur original")
    print(f"   Copies dont la structure diffère : {structure}")
    print("   Balises dont la valeur a changé :")
    for c, n in changees.most_common():
        print(f"     {c} : {n} fichiers")
    print(f"     toutes les autres ({len(presentes - set(changees))} balises) : 0")
    print("\n2. Évaluation : balises comparées à ce que lit la chaîne")
    for nom, balise in zip(NOMS_CHAMPS, BALISES.values(), strict=True):
        print(f"     {nom} : {balise}")
    print(f"   Lues seulement pour trier ou regrouper : {', '.join(BALISES_TRI)}")
    ignorees = presentes - set(BALISES.values()) - set(BALISES_TRI)
    print(f"   Jamais utilisées : les {len(ignorees)} autres balises")
    res = charger_resultats(sortie)
    tailles = {
        len(m[c])
        for r in res
        for b in r["lectures"].values()
        for m in b.get("methodes", {}).values()
        for c in ("juste", "juste_repare", "trouve")
    }
    if res:
        print(f"\n3. Résultats : {len(res)} factures, champs notés par facture : {sorted(tailles)}")


# --------------------------------------------------------------------------- 2. évaluation
def centimes(v: str) -> int | None:
    try:
        return round(float(v.replace(",", ".")) * 100)
    except ValueError:
        return None


def verite(x: dict[str, str]) -> dict:
    from gedbench.evaluation.normalize import normalize

    out = {f: normalize(f, x.get(BALISES[f])) for f in ("invoice_number", "issue_date")}
    return out | {f: centimes(x.get(BALISES[f], "")) for f in ("total_ht", "total_tva", "total_ttc")}


_MONTANT = re.compile(r"\d{1,3}(?:[   .,]\d{3})+[.,]\d{2}(?!\d)|\d+[.,]\d{2}(?!\d)")
_DATE = re.compile(
    r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)|(?<!\d)\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}(?!\d)|(?<!\d)\d{1,2}(?:er)?\s+[a-zéûA-ZÉÛ]+\s+\d{4}"
)


def lisible(texte: str, vrai: dict) -> list[bool]:
    """La valeur attendue figure-t-elle dans le texte lu ? Plafond de tout extracteur."""
    from gedbench.evaluation.normalize import normalize, parse_amount, parse_date

    # Deux lectures des montants : avec et sans espace de milliers (« 2 100,00 » peut être 2 puis 100,00)
    montants = {parse_amount(m) for m in _MONTANT.findall(texte)}
    montants |= {parse_amount(m) for m in re.findall(r"\d+[.,]\d{2}(?!\d)", texte)}
    dates = {parse_date(d) for d in _DATE.findall(texte)}
    numero = vrai["invoice_number"]
    return [
        bool(numero) and numero in (normalize("invoice_number", texte) or "").replace("\n", ""),
        vrai["issue_date"] in dates,
        *(vrai[f] in montants for f in ("total_ht", "total_tva", "total_ttc")),
    ]


def lire_tesseract(pdf: Path, doc_id: str):
    from gedbench.corpus.degrade import rasterize
    from gedbench.extraction.base import Page
    from gedbench.ocr.engines import get_engine
    from gedbench.preprocessing.binarize import binarize

    img = rasterize(pdf, 300)
    if max(img.shape) > 5000:  # page hors format : même lecture, résolution réduite
        img = rasterize(pdf, int(300 * 5000 / max(img.shape)))
    res = get_engine("tesseract").read(binarize(img, "sauvola", dpi=300))
    return Page(
        doc_id, res.text, [[w.text, w.conf, w.x0, w.y0, w.x1, w.y1] for w in res.words], *res_dim(res)
    )


def lire_couche_texte(pdf: Path, doc_id: str):
    from gedbench.extraction.base import Page
    from gedbench.ocr.engines import get_engine

    res = get_engine("pdftext").read_pdf(pdf, 300)
    return Page(
        doc_id, res.text, [[w.text, w.conf, w.x0, w.y0, w.x1, w.y1] for w in res.words], *res_dim(res)
    )


def res_dim(res) -> tuple[int, int]:
    return max(res.width, 1), max(res.height, 1)


def structure_pdf(pdf: Path) -> tuple[int, bool]:
    import pypdfium2 as pdfium

    d = pdfium.PdfDocument(str(pdf))
    try:
        return len(d), d[0].get_textpage().count_chars() >= 200
    finally:
        d.close()


def memoire_libre() -> int | None:
    try:
        s = subprocess.run(["memory_pressure", "-Q"], capture_output=True, text=True, timeout=10).stdout
        m = re.search(r"free percentage:\s*(\d+)", s)
        return int(m.group(1)) if m else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def charger_resultats(sortie: Path) -> list[dict]:
    chemin, lignes = sortie / "resultats.jsonl", []
    if chemin.exists():
        for ligne in chemin.read_text(encoding="utf-8").splitlines():
            try:
                lignes.append(json.loads(ligne))
            except json.JSONDecodeError:  # dernière ligne coupée par un arrêt brutal : sera refaite
                continue
    return lignes


def inventaire(sortie: Path) -> list[dict]:
    with open(sortie / "correspondance.csv", encoding="utf-8") as f:
        docs = list(csv.DictReader(f))
    fournisseurs: dict[str, int] = {}
    for d in docs:
        x = lire_xml(sortie / "xml" / f"{d['id']}.xml")
        d["verite"] = verite(x)
        d["type"] = x.get("INVOICE_TYPE", "")
        d["origine"] = bool(x.get("DOC_ORIGINAL_INVOICE_NUM"))
        d["fournisseur"] = fournisseurs.setdefault(x.get("SUPPLIER_REF", ""), len(fournisseurs))
        d["pages"], d["couche_texte"] = structure_pdf(Path(d["pdf"]))
    courant = Counter(d["type"] for d in docs).most_common(1)[0][0]
    for d in docs:  # avoir : type minoritaire, ou renvoi à une facture d'origine
        d["avoir"] = d["type"] != courant or d["origine"]
    return docs


def evaluer(sortie: Path, limite: int | None) -> None:
    if not (sortie / "correspondance.csv").exists():
        sys.exit("Lancer d'abord l'étape « anonymiser ».")
    import logging

    logging.disable(logging.WARNING)
    from gedbench.config import load_config
    from gedbench.evaluation.normalize import normalize
    from gedbench.evaluation.routing import deterministic_checks
    from gedbench.extraction.base import FIELDS
    from gedbench.pipeline.extract_stage import make_extractor
    from gedbench.validation.rules import repair_invoice_number

    cfg = load_config()
    print("Inventaire des factures…", flush=True)
    docs = [d for d in inventaire(sortie) if not d["avoir"]]
    docs.sort(key=lambda d: (d["pages"] > 1, d["id"]))  # une page d'abord : résultat principal
    faits = {r["id"] for r in charger_resultats(sortie)}
    reste = [d for d in docs if d["id"] not in faits]
    total_reste = len(reste)
    if limite:
        reste = reste[:limite]
    print(f"{len(docs)} factures hors avoirs, {len(docs) - total_reste} déjà faites, {len(reste)} à traiter")
    if not reste:
        return
    extracteurs = {m: make_extractor(m, cfg, "random") for m in METHODES}
    for m in ("camembert", "lilt"):
        extracteurs[m].load()

    chemin = sortie / "resultats.jsonl"
    if chemin.exists() and not chemin.read_bytes().endswith(b"\n"):
        with open(chemin, "a", encoding="utf-8") as f:
            f.write("\n")
    t0 = time.perf_counter()
    with open(chemin, "a", encoding="utf-8") as f:
        for k, d in enumerate(reste, 1):
            t_doc = time.perf_counter()
            r = {c: d[c] for c in ("id", "pages", "couche_texte", "fournisseur")} | {"lectures": {}}
            lecteurs = {"tesseract": lire_tesseract}
            if d["couche_texte"]:
                lecteurs["couche_texte"] = lire_couche_texte
            for lecture, lire in lecteurs.items():
                try:
                    page = lire(Path(d["pdf"]), d["id"])
                    bloc = {"lisible": lisible(page.text, d["verite"]), "methodes": {}}
                    for m, ext in extracteurs.items():
                        res = ext.extract(page)
                        v = res.values
                        rep = v | {"invoice_number": repair_invoice_number(v.get("invoice_number"))}
                        bloc["methodes"][m] = {
                            "juste": [normalize(c, v.get(c)) == d["verite"][c] for c in CHAMPS],
                            "juste_repare": [normalize(c, rep.get(c)) == d["verite"][c] for c in CHAMPS],
                            "trouve": [v.get(c) is not None for c in CHAMPS],
                            "conf": [round(res.confidence.get(c) or 0.0, 6) for c in FIELDS],
                            "ocr": [round(res.ocr_confidence.get(c) or 0.0, 4) for c in FIELDS],
                            "controles": {a: bool(b) for a, b in deterministic_checks(rep).items()},
                        }
                    r["lectures"][lecture] = bloc
                except Exception as e:  # type de l'erreur seulement : son message peut citer le document
                    r["lectures"][lecture] = {"erreur": type(e).__name__}
            r["secondes"] = round(time.perf_counter() - t_doc, 2)
            f.write(json.dumps(r) + "\n")
            f.flush()
            if k % 10 == 0 or k == len(reste):
                s = (time.perf_counter() - t0) / k
                print(
                    f"{k}/{len(reste)}  {s:.1f} s par facture, reste {s * (len(reste) - k) / 60:.0f} min",
                    flush=True,
                )
            if k % 20 == 0 and (libre := memoire_libre()) is not None and libre < 12:
                sys.exit("Mémoire libre sous 12 % : arrêt propre. Fermer des applications puis relancer.")
    s = (time.perf_counter() - t0) / len(reste)
    encore = total_reste - len(reste)
    if encore:
        print(f"Il reste {encore} factures, environ {s * encore / 60:.0f} min.")


# --------------------------------------------------------------------------- 3. rapport
def seuils_figes(cfg, methode: str):
    """Combinaison des confiances et seuils appris sur le jeu de test SYNTH-FR uniquement."""
    import numpy as np
    import pandas as pd
    from sklearn.linear_model import LogisticRegression

    from gedbench.evaluation.honest_routing import _arrays, _threshold
    from gedbench.pipeline.extract_stage import load_extractions

    gt = pd.read_parquet(cfg.path("bronze") / "ground_truth.parquet")
    a = load_extractions(cfg)
    a = a[(a.extractor == methode) & (a.split == "random") & (a.condition == "numerise")].reset_index(
        drop=True
    )
    juste, conf, ocr, ctrl = _arrays(a, gt)
    modeles = []
    for j in range(juste.shape[1]):
        y = juste[:, j]
        if y.all() or not y.any():
            modeles.append(float(y.mean()))
        else:
            x = np.column_stack([conf[:, j], ocr[:, j]])
            modeles.append(LogisticRegression(C=10.0, max_iter=1000).fit(x, y))

    def score(c, o):
        cols = [
            np.full(len(c), m)
            if isinstance(m, float)
            else m.predict_proba(np.column_stack([c[:, j], o[:, j]]))[:, 1]
            for j, m in enumerate(modeles)
        ]
        return np.min(cols, axis=0)

    s = score(conf, ocr)
    return score, {t: _threshold(s, juste.all(axis=1), ctrl, t) for t in CIBLES}


def rapport(sortie: Path) -> None:
    import numpy as np

    from gedbench.config import load_config

    cfg = load_config()
    res = charger_resultats(sortie)
    if not res:
        sys.exit("Aucun résultat : lancer d'abord l'étape « evaluer ».")
    tous = inventaire(sortie)
    attendus = [d for d in tous if not d["avoir"]]
    rng = np.random.default_rng(GRAINE)

    def ic(x, g) -> tuple[float, float]:
        """Intervalle à 95 % par bootstrap sur les fournisseurs, et non sur les factures."""
        _, g = np.unique(g, return_inverse=True)
        s, n = np.bincount(g, x), np.bincount(g)
        i = rng.integers(0, len(n), (2000, len(n)))
        return tuple(np.quantile(s[i].sum(1) / n[i].sum(1), [0.025, 0.975]))

    def p(x) -> str:
        return f"{100 * x:.1f}".replace(".", ",")

    def avec_ic(x, g) -> str:
        x = np.asarray(x, float)
        if not len(x):
            return "—"
        if len(set(g)) < 5:
            return f"{p(x.mean())} %"
        lo, hi = ic(x, g)
        return f"{p(x.mean())} % [{p(lo)} ; {p(hi)}]"

    def f1(blocs, j=None) -> str:
        juste, trouve = (np.array([b[c] for b in blocs]) for c in ("juste", "trouve"))
        if j is not None:
            juste, trouve = juste[:, [j]], trouve[:, [j]]
        # Les cinq champs sont toujours attendus : F1 = 2 × justes / (renvoyés + attendus)
        return f"{2 * juste.sum() / (trouve.sum() + juste.size):.3f}".replace(".", ",")

    une, plusieurs = [r for r in res if r["pages"] == 1], [r for r in res if r["pages"] > 1]
    erreurs = sum("erreur" in b for r in res for b in r["lectures"].values())
    L = ["# Chaîne figée face à de vraies factures : résultats agrégés\n"]
    if len(res) < len(attendus):
        L.append(f"**Résultats partiels : {len(res)} factures traitées sur {len(attendus)}.**\n")
    L += [
        "Aucun réentraînement, aucun seuil réglé sur ces factures. Cinq champs comparés au XML : numéro, date, "
        "total HT, montant de TVA, total TTC. Seule la première page est lue. Intervalles à 95 % par bootstrap sur "
        "les fournisseurs. La référence est le XML, qui peut lui-même contenir des erreurs. « Valeur lisible » est approchée : la valeur attendue est "
        "cherchée dans le texte lu, sans vérifier sa place.\n",
        f"Balises XML comparées ({len(BALISES)}) : {', '.join(BALISES.values())}. Balises lues seulement pour "
        f"trier ou regrouper, jamais évaluées : {', '.join(BALISES_TRI)}.\n",
        "| Jeu | Nombre |",
        "|---|---|",
        f"| Factures distinctes avec XML | {len(tous)} |",
        f"| Avoirs probables écartés | {len(tous) - len(attendus)} |",
        f"| Factures d'une page traitées | {len(une)} |",
        f"| Factures de plusieurs pages traitées | {len(plusieurs)} |",
        f"| Fournisseurs distincts (factures traitées) | {len({r['fournisseur'] for r in res})} |",
        f"| Factures traitées avec couche texte | {sum(r['couche_texte'] for r in res)} |",
        f"| Lectures en erreur (exclues des mesures) | {erreurs} |",
        f"| Temps médian par facture | {np.median([r['secondes'] for r in res]):.1f} s |",
    ]

    def section(titre, rs, lecture):
        rs = [r for r in rs if "methodes" in r["lectures"].get(lecture, {})]
        if len(rs) < 10:
            return
        g = [r["fournisseur"] for r in rs]
        lis = np.array([r["lectures"][lecture]["lisible"] for r in rs])
        L.append(f"\n## {titre} ({len(rs)} factures)\n")
        L.append(
            f"Plafond de lecture, cinq valeurs retrouvées dans le texte lu : {avec_ic(lis.all(1), g)}.\n"
        )
        L.append("| Méthode | F1 sur 5 champs | Cinq champs justes | Après réparation du numéro |")
        L.append("|---|---|---|---|")
        blocs = {m: [r["lectures"][lecture]["methodes"][m] for r in rs] for m in METHODES}
        for m, b in blocs.items():
            L.append(
                f"| {NOMS[m]} | {f1(b)} | {avec_ic([all(x['juste']) for x in b], g)} | "
                f"{avec_ic([all(x['juste_repare']) for x in b], g)} |"
            )
        L.append("\n| Champ (F1) | Valeur lisible | " + " | ".join(NOMS[m] for m in METHODES) + " |")
        L.append("|---" * (len(METHODES) + 2) + "|")
        for j, nom in enumerate(NOMS_CHAMPS):
            L.append(
                f"| {nom} | {p(lis[:, j].mean())} % | " + " | ".join(f1(blocs[m], j) for m in METHODES) + " |"
            )

    section("Résultat principal : une page, Tesseract", une, "tesseract")
    section("Une page, couche texte du PDF", une, "couche_texte")
    avec = [r for r in une if r["couche_texte"]]
    section("Une page, Tesseract, mêmes factures que la couche texte", avec, "tesseract")
    section("Plusieurs pages, première page seulement, Tesseract", plusieurs, "tesseract")

    L += [
        "\n## Routage : seuils réglés sur SYNTH-FR, appliqués tels quels (une page, Tesseract)\n",
        "Accepter un document exige les neuf champs et les cinq contrôles ; la précision n'est vérifiée que sur "
        "les cinq champs présents dans le XML.\n",
        "| Méthode | Précision visée | Traité sans intervention | Précision obtenue | Erreurs passées / acceptées |",
        "|---|---|---|---|---|",
    ]
    rs = [r for r in une if "methodes" in r["lectures"]["tesseract"]]
    g = np.array([r["fournisseur"] for r in rs])
    controles = []
    for m in ("lilt", "camembert"):
        b = [r["lectures"]["tesseract"]["methodes"][m] for r in rs]
        if not b:
            continue
        score, taus = seuils_figes(cfg, m)
        s = score(np.array([x["conf"] for x in b]), np.array([x["ocr"] for x in b]))
        ok = np.array([all(x["juste_repare"]) for x in b])
        ctrl = np.array([all(x["controles"].values()) for x in b])
        for t, tau in taus.items():
            acc = (s >= tau) & ctrl
            L.append(
                f"| {NOMS[m]} | {100 * t:.0f} % | {avec_ic(acc, g)} | {avec_ic(ok[acc], g[acc])} | "
                f"{int((acc & ~ok).sum())} / {int(acc.sum())} |"
            )
        controles.append((m, b))
    L += ["\n| Contrôle satisfait | " + " | ".join(NOMS[m] for m, _ in controles) + " |"]
    L.append("|---" * (len(controles) + 1) + "|")
    if controles:
        for c in controles[0][1][0]["controles"]:
            L.append(
                f"| {c} | "
                + " | ".join(f"{p(np.mean([x['controles'][c] for x in b]))} %" for _, b in controles)
                + " |"
            )
    (sortie / "rapport_agrege.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    # Trente désaccords à contrôler à l'œil : chemins et champs, jamais les valeurs
    verif = sortie / "a_verifier.csv"
    if not verif.exists() and len(res) >= len(attendus):
        chemins = {d["id"]: d for d in tous}
        faux = [r for r in rs if not all(r["lectures"]["tesseract"]["methodes"]["lilt"]["juste_repare"])]
        with open(verif, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(("id", "pdf", "xml", "champs_en_desaccord", "xml_juste_oui_non"))
            for r in random.Random(GRAINE).sample(faux, min(30, len(faux))):
                j = r["lectures"]["tesseract"]["methodes"]["lilt"]["juste_repare"]
                d = chemins[r["id"]]
                w.writerow(
                    (
                        r["id"],
                        d["pdf"],
                        d["xml"],
                        " ".join(c for c, o in zip(CHAMPS, j, strict=True) if not o),
                        "",
                    )
                )
        os.chmod(verif, 0o600)
        print("a_verifier.csv écrit : à garder sur le Mac.")
    print("rapport_agrege.md écrit : à relire avant de le transmettre.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Chaîne figée face à de vraies factures, en local.")
    sp = ap.add_subparsers(dest="etape", required=True)
    a = sp.add_parser("anonymiser")
    a.add_argument("source", type=Path)
    a.add_argument(
        "--champs", default="COMPANY,TARGET", help="balises à remplacer, séparées par des virgules"
    )
    c = sp.add_parser("controler")
    e = sp.add_parser("evaluer")
    e.add_argument("--limite", type=int, help="ne traiter que les N prochaines factures")
    r = sp.add_parser("rapport")
    for s in (a, c, e, r):
        s.add_argument("--sortie", type=Path, default=SORTIE)
    args = ap.parse_args()
    if args.etape == "anonymiser":
        champs = [c.strip() for c in args.champs.split(",") if c.strip()]
        if interdits := set(champs) & (set(BALISES.values()) | {"SUPPLIER_REF", "INVOICE_TYPE"}):
            sys.exit(f"Balises nécessaires à l'évaluation, non remplaçables : {', '.join(sorted(interdits))}")
        anonymiser(args.source, args.sortie, champs)
    elif args.etape == "controler":
        controler(args.sortie)
    elif args.etape == "evaluer":
        evaluer(args.sortie, args.limite)
    else:
        rapport(args.sortie)


if __name__ == "__main__":
    main()
