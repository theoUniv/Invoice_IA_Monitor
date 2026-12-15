# ruff: noqa: E501
"""Rapport agrégé de l'ajustement sur factures réelles : aucune valeur, aucun nom, aucun identifiant."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import numpy as np

from gedbench.config import ROOT, git_revision, load_config
from gedbench.evaluation.honest_routing import _fit_scores, _threshold
from gedbench.evaluation.normalize import normalize, parse_amount, parse_date
from gedbench.reel.finetune import CHAMPS, GRAINE, TRAVAIL, charger, empreinte, jeu, vf
from gedbench.reporting.markdown import fr_number, fr_pct
from gedbench.validation.rules import amounts_consistent, repair_invoice_number

NOMS = {
    "invoicer": "Invoicer, chaîne actuelle",
    "rules": "Règles généralistes",
    "camembert_synth": "CamemBERT ajusté sur SYNTH-FR",
    "lilt_synth": "LiLT ajusté sur SYNTH-FR",
    "camembert_reel": "CamemBERT ajusté sur factures réelles",
    "lilt_reel": "LiLT ajusté sur factures réelles",
}
REEL = ("camembert_reel", "lilt_reel")
CIBLES = (0.95, 0.98)
TIRAGES = 2000


def controles(v: dict) -> bool:
    """Variante à cinq champs : tous présents, date valide, HT + TVA = TTC."""
    ht, tva, ttc = (parse_amount(v.get(c)) for c in ("total_ht", "total_tva", "total_ttc"))
    return (
        all(v.get(c) for c in CHAMPS)
        and parse_date(v.get("issue_date")) is not None
        and None not in (ht, tva, ttc)
        and amounts_consistent(ht / 100, tva / 100, ttc / 100)
    )


class Tirage:
    """Bootstrap sur les fournisseurs ; les mêmes tirages servent à toutes les méthodes (apparié)."""

    def __init__(self, fournisseurs):
        _, self.g = np.unique(fournisseurs, return_inverse=True)
        self.k = int(self.g.max()) + 1
        self.i = np.random.default_rng(GRAINE).integers(0, self.k, (TIRAGES, self.k))

    def rapport(self, num, den) -> tuple[float, float, float]:
        num, den = np.asarray(num, float), np.asarray(den, float)
        if den.sum() == 0:
            return float("nan"), float("nan"), float("nan")
        a, b = np.bincount(self.g, num, self.k), np.bincount(self.g, den, self.k)
        n, d = a[self.i].sum(1), b[self.i].sum(1)
        r = n[d > 0] / d[d > 0]
        return (float(num.sum() / den.sum()), *(float(q) for q in np.quantile(r, [0.025, 0.975])))


def _pct(t) -> str:
    return (
        "—" if np.isnan(t[0]) else f"{fr_pct(t[0])} [{fr_number(100 * t[1], 1)} ; {fr_number(100 * t[2], 1)}]"
    )


def _f1(t) -> str:
    return f"{fr_number(t[0])} [{fr_number(t[1])} ; {fr_number(t[2])}]"


def _pts(t) -> str:
    return " ".join(
        [f"{100 * t[0]:+.1f}".replace(".", ","), f"[{fr_number(100 * t[1], 1)} ; {fr_number(100 * t[2], 1)}]"]
    )


def charger_tout():
    docs = [d for d in jeu() if d["role"] != "train"]
    tout = {}
    for m in NOMS:
        pred = json.loads((TRAVAIL / f"predictions_{m}.json").read_text(encoding="utf-8"))
        rep = []
        for d in docs:
            v = pred[d["id"]]["valeurs"]
            rep.append(v | {"invoice_number": repair_invoice_number(v["invoice_number"])})
        tout[m] = {
            "juste": np.array(
                [[normalize(c, pred[d["id"]]["valeurs"][c]) == d["verite"][c] for c in CHAMPS] for d in docs]
            ),
            "juste_rep": np.array(
                [
                    [normalize(c, v[c]) == d["verite"][c] for c in CHAMPS]
                    for d, v in zip(docs, rep, strict=True)
                ]
            ),
            "trouve": np.array([[pred[d["id"]]["valeurs"][c] is not None for c in CHAMPS] for d in docs]),
            "conf": np.array([pred[d["id"]]["conf"] for d in docs]),
            "ocr": np.array([pred[d["id"]]["ocr"] for d in docs]),
            "ctrl": np.array([controles(v) for v in rep]),
        }
    return docs, tout


def router(r: dict, reglage: np.ndarray, test: np.ndarray, fournisseurs: np.ndarray) -> dict[float, tuple]:
    """Combinaison des confiances et seuils appris sur le réglage seul, appliqués au test."""
    ok = r["juste_rep"].all(1)
    pli = np.unique(fournisseurs[reglage], return_inverse=True)[1]
    pli = np.random.default_rng(GRAINE).permutation(pli.max() + 1)[pli] % 5
    s = np.zeros(len(reglage))
    for k in range(5):
        s[pli == k] = _fit_scores(r["conf"], r["ocr"], r["juste_rep"], reglage[pli != k], reglage[pli == k])
    st = _fit_scores(r["conf"], r["ocr"], r["juste_rep"], reglage, test)
    out = {}
    for t in CIBLES:
        tau = _threshold(s, ok[reglage], r["ctrl"][reglage], t)
        acc_r = (s >= tau) & r["ctrl"][reglage]
        out[t] = (tau, acc_r, (st >= tau) & r["ctrl"][test])
    return out


def ecrire() -> None:
    cfg = load_config()
    docs, res = charger_tout()
    roles = np.array([d["role"] for d in docs])
    fourn = np.array([d["fournisseur"] for d in docs])
    npages = np.array([d["pages"] for d in docs])
    lis = np.array([vf.lisible("\n".join(p.text for p in charger(d["id"])), d["verite"]) for d in docs])
    test, reglage = np.where(roles == "test")[0], np.where(roles == "reglage")[0]
    tout_jeu = jeu()

    poids = {
        m: empreinte(cfg.path("data") / "models" / f"{m.replace('_reel', '')}-reel5" / "model.safetensors")
        for m in REEL
    }
    L = [
        "# Ajustement sur factures réelles, cinq champs : résultats agrégés\n",
        "> **Provenance**  ",
        f"> Généré le : `{datetime.now(UTC):%Y-%m-%d %H:%M UTC}`  ",
        f"> Commit : `{git_revision()}`  ",
        f"> Empreinte de configuration : `{cfg.fingerprint}`  ",
        f"> Graine : `{GRAINE}`  ",
        f"> Empreinte du découpage et des étiquettes : `{empreinte(TRAVAIL / 'jeu.json')}`  ",
        f"> Empreintes des poids : CamemBERT `{poids['camembert_reel']}`, LiLT `{poids['lilt_reel']}`  \n",
        "## Protocole\n",
        "- **Cible** : cinq champs du XML (numéro, date, total HT, montant de TVA, total TTC), avoirs probables "
        "écartés comme en 3.8.",
        "- **Lecture** : toutes les pages ; couche texte du PDF si la page en a une, sinon Tesseract (300 ppp, "
        "Sauvola). L'essai 3.8 ne lisait que la première page et son résultat principal passait par Tesseract : "
        "ses chiffres ne sont pas directement comparables à ceux-ci. Toutes les méthodes sont donc refaites ici "
        "sur la même lecture et le même test.",
        "- **Étiquetage faible** : chaque valeur du XML est cherchée dans les mots lus ; si elle apparaît "
        "plusieurs fois, l'occurrence dont le libellé correspond le mieux est retenue et les autres sont "
        "ignorées par la perte. Aucune étiquette n'a été vérifiée à la main.",
        "- **Découpage par fournisseur** : 60 % des fournisseurs à l'entraînement, 20 % au réglage, 20 % au test. "
        "Les références qui partagent un même SIREN rare sont réunies avant le tirage.",
        "- **Modèles** : mêmes hyperparamètres que sur SYNTH-FR (10 époques, plongements de mots de LiLT gelés), "
        "une seule graine. Le réglage ne sert qu'aux seuils de routage, pas au choix du modèle.",
        "- **Incertitude** : intervalles à 95 % par bootstrap sur les fournisseurs (2 000 tirages), communs à "
        "toutes les méthodes pour les comparaisons appariées.\n",
        "| Jeu | Factures | Fournisseurs | D'une page | Au moins une valeur retrouvée | Les cinq retrouvées |",
        "|---|---|---|---|---|---|",
    ]
    for r, nom in (("train", "Entraînement"), ("reglage", "Réglage"), ("test", "Test")):
        ds = [d for d in tout_jeu if d["role"] == r]
        t = np.array([[d["trouve"][c] for c in CHAMPS] for d in ds])
        L.append(
            f"| {nom} | {len(ds)} | {len({d['fournisseur'] for d in ds})} | {sum(d['pages'] == 1 for d in ds)} "
            f"| {fr_pct(t.any(1).mean())} | {fr_pct(t.all(1).mean())} |"
        )
    t = np.array([[d["trouve"][c] for c in CHAMPS] for d in tout_jeu if d["role"] == "train"])
    L.append(
        "\nValeur retrouvée à l'entraînement, par champ : "
        + ", ".join(f"{n} {fr_pct(v)}" for n, v in zip(vf.NOMS_CHAMPS, t.mean(0), strict=True))
        + "."
    )

    def section(titre: str, idx: np.ndarray) -> None:
        if len(idx) < 10:
            return
        b, n = Tirage(fourn[idx]), np.ones(len(idx))
        L.append(f"\n## {titre} ({len(idx)} factures, {b.k} fournisseurs)\n")
        L.append(
            f"Plafond de lecture, cinq valeurs présentes dans le texte lu : {_pct(b.rapport(lis[idx].all(1), n))}.\n"
        )
        L.append("| Méthode | F1 sur 5 champs | Cinq champs justes | Après réparation du numéro |")
        L.append("|---|---|---|---|")
        for m, nom in NOMS.items():
            r = res[m]
            f1 = b.rapport(2 * r["juste"][idx].sum(1), r["trouve"][idx].sum(1) + len(CHAMPS))
            L.append(
                f"| {nom} | {_f1(f1)} | {_pct(b.rapport(r['juste'][idx].all(1), n))} | "
                f"{_pct(b.rapport(r['juste_rep'][idx].all(1), n))} |"
            )
        L.append("\n| Champ (F1) | Valeur lisible | " + " | ".join(NOMS.values()) + " |")
        L.append("|---" * (len(NOMS) + 2) + "|")
        for j, nom in enumerate(vf.NOMS_CHAMPS):
            cells = [
                fr_number(2 * r["juste"][idx, j].sum() / (r["trouve"][idx, j].sum() + len(idx)))
                for r in res.values()
            ]
            L.append(f"| {nom} | {fr_pct(lis[idx, j].mean())} | " + " | ".join(cells) + " |")

    section("Test, toutes les factures", test)
    section("Test, factures d'une page", test[npages[test] == 1])
    section("Test, factures de plusieurs pages", test[npages[test] > 1])

    b, n = Tirage(fourn[test]), np.ones(len(test))
    L += [
        f"\n## Comparaisons appariées (test, {len(test)} factures)\n",
        "Écart en points, première méthode moins seconde, sur les mêmes factures et les mêmes tirages de "
        "fournisseurs. Un intervalle qui exclut zéro indique un écart établi.\n",
        "| Comparaison | Cinq champs justes | Exactitude par champ |",
        "|---|---|---|",
    ]
    for x, y in (
        ("camembert_reel", "rules"),
        ("lilt_reel", "rules"),
        ("camembert_reel", "camembert_synth"),
        ("lilt_reel", "lilt_synth"),
        ("lilt_reel", "camembert_reel"),
    ):
        jx, jy = res[x]["juste"][test].astype(float), res[y]["juste"][test].astype(float)
        L.append(
            f"| {NOMS[x]} − {NOMS[y]} | {_pts(b.rapport(jx.min(1) - jy.min(1), n))} | "
            f"{_pts(b.rapport((jx - jy).sum(1), n * len(CHAMPS)))} |"
        )

    L += [
        "\n## Routage à cinq champs\n",
        "Accepter une facture exige les cinq champs, une date valide, HT + TVA = TTC et un score au-dessus du "
        "seuil. Ni le SIRET ni le numéro de TVA ne sont exigés, contrairement à la chaîne de 3.8. Combinaison "
        "des confiances et seuils appris sur le jeu de réglage seul.\n",
        "| Méthode | Précision visée | Automatisées (réglage) | Automatisées (test) | Précision obtenue (test) | "
        "Erreurs passées / acceptées |",
        "|---|---|---|---|---|---|",
    ]
    for m in (*REEL, "lilt_synth", "camembert_synth"):
        ok = res[m]["juste_rep"].all(1)
        for cible, (tau, acc_r, acc) in router(res[m], reglage, test, fourn).items():
            if np.isinf(tau):
                L.append(
                    f"| {NOMS[m]} | {fr_pct(cible, 0)} | aucun seuil n'atteint la cible | 0 % | — | 0 / 0 |"
                )
                continue
            L.append(
                f"| {NOMS[m]} | {fr_pct(cible, 0)} | {fr_pct(acc_r.mean())} | {_pct(b.rapport(acc, n))} | "
                f"{_pct(b.rapport(acc & ok[test], acc))} | {int((acc & ~ok[test]).sum())} / {int(acc.sum())} |"
            )
    L += [
        "\nContrôles seuls (sans seuil de confiance) :\n",
        "| Méthode | Passent les contrôles | Dont cinq champs justes |",
        "|---|---|---|",
    ]
    for m in ("rules", "lilt_synth", *REEL):
        c, ok = res[m]["ctrl"][test], res[m]["juste_rep"][test].all(1)
        L.append(f"| {NOMS[m]} | {_pct(b.rapport(c, n))} | {_pct(b.rapport(c & ok, c))} |")
    tailles = np.sort(np.unique(fourn[test], return_counts=True)[1])[::-1]
    L += [
        "\n## Limites\n",
        f"- Le test compte {b.k} fournisseurs, mais les trois plus gros pèsent {fr_pct(tailles[:3].sum() / len(test))} "
        "des factures : les intervalles sont larges pour cette raison.",
        "- Une seule entreprise destinataire, un seul tirage du découpage, une seule graine d'entraînement.",
        "- La référence est le XML : une erreur de saisie y compte comme une erreur du modèle.",
        "- Les étiquettes d'entraînement sont déduites du XML, pas posées par un annotateur.",
    ]
    sortie = ROOT / "reports" / "real_finetune"
    sortie.mkdir(parents=True, exist_ok=True)
    (sortie / "rapport.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
