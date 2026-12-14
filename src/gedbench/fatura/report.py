"""Rapport 06 : FATURA, un jeu externe, en validation croisée par gabarits.

Les intervalles de confiance rééchantillonnent les **gabarits** (bootstrap par grappes), pas les
documents : deux factures d'un même gabarit ne sont pas deux observations indépendantes. Les seuils
de la chaîne hybride sont choisis sur les gabarits de validation de chaque pli, puis appliqués tels
quels aux gabarits de test ; le rapport montre aussi ce qu'on aurait annoncé en les choisissant sur
le test, pour mesurer cet optimisme.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from gedbench.config import Config
from gedbench.fatura.data import FIELDS, OUT, norm
from gedbench.logs import get_logger

log = get_logger(__name__)
NAMES = {"rules": "Règles", "xlmr": "XLM-R (texte seul)", "lilt": "LiLT (texte + position)"}
TARGETS = (0.95, 0.98)
B = 2000


# --------------------------------------------------------------------------- chargement
def strip_glued_label(values: dict) -> dict:
    """« to:Patrick Walker » → « Patrick Walker » : l'OCR colle le libellé au nom (« Bill to:Patrick »),
    et un étiquetage par mot ne peut pas les séparer. Règle ajoutée APRÈS examen des erreurs."""
    import re

    return {
        f: (re.sub(r"^[^\s:]*:", "", v).strip() or v) if f in ("client_name", "supplier_name") and v else v
        for f, v in values.items()
    }


def load(manifest: pd.DataFrame, clean: bool = False) -> pd.DataFrame:
    parts = sorted((OUT / "gold").glob("*__*__*.parquet"))
    df = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
    for c in ("values", "confidence", "ocr_confidence"):
        df[c] = df[c].map(json.loads)
    if clean:
        df["values"] = df["values"].map(strip_glued_label)
    truth = manifest.set_index("doc_id")
    df["template"] = df.doc_id.map(truth.template)
    gt = df.doc_id.map(lambda d: json.loads(truth.at[d, "values"]))
    df["correct"] = [
        [norm(f, p.get(f)) == norm(f, g.get(f)) for f in FIELDS]
        for p, g in zip(df["values"], gt, strict=True)
    ]
    df["present"] = [[g.get(f) is not None for f in FIELDS] for g in gt]
    df["predicted"] = [[p.get(f) is not None for f in FIELDS] for p in df["values"]]
    df["doc_ok"] = df.correct.map(all)
    return df


# --------------------------------------------------------------------------- statistiques
def cluster_boot(df: pd.DataFrame, stat, seed: int = 0) -> tuple[float, float, float]:
    """Bootstrap par grappes de gabarits : on tire des gabarits avec remise, avec tous leurs documents."""
    groups = [g for _, g in df.groupby("template")]
    point = stat(df)
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(B):
        pick = rng.integers(0, len(groups), len(groups))
        vals.append(stat(pd.concat([groups[i] for i in pick])))
    return point, float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))


def paired_boot(a: pd.DataFrame, b: pd.DataFrame, seed: int = 0) -> tuple[float, float, float, float]:
    """Écart d'exactitude document (a − b) sur les mêmes documents, bootstrap par gabarits apparié."""
    m = a[["doc_id", "template", "doc_ok"]].merge(b[["doc_id", "doc_ok"]], on="doc_id", suffixes=("_a", "_b"))
    m["d"] = m.doc_ok_a.astype(float) - m.doc_ok_b.astype(float)
    per_t = m.groupby("template").d.agg(["sum", "count"])
    s, n = per_t["sum"].to_numpy(), per_t["count"].to_numpy()
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(B):
        i = rng.integers(0, len(s), len(s))
        vals.append(s[i].sum() / n[i].sum())
    vals = np.array(vals)
    p_two = float(min(1.0, 2 * min((vals <= 0).mean(), (vals >= 0).mean())))
    return float(m.d.mean()), float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975)), p_two


def f1(df: pd.DataFrame) -> float:
    c, p, q = (np.array(df[k].tolist()) for k in ("correct", "present", "predicted"))
    tp = (c & p & q).sum()
    fp = (q & ~c).sum()
    fn = (p & ~(c & q)).sum()
    return float(2 * tp / max(2 * tp + fp + fn, 1))


def doc_acc(df: pd.DataFrame) -> float:
    return float(df.doc_ok.mean())


def field_acc(df: pd.DataFrame) -> float:
    return float(np.array(df.correct.tolist()).mean())


def pct(x: float) -> str:
    return f"{100 * x:.1f}".replace(".", ",")


def ci(t: tuple) -> str:
    return f"{pct(t[0])} % [{pct(t[1])} ; {pct(t[2])}]"


# --------------------------------------------------------------------------- chaîne hybride
def checks_ok(values: dict) -> bool:
    """Contrôles déterministes disponibles sur FATURA : formats seulement. L'égalité HT + TVA = TTC
    n'y est jamais vérifiée (remises et arrondis du générateur), elle ne peut donc pas servir."""
    for f in ("total_ht", "total_tva", "total_ttc"):
        if values.get(f) is not None and norm(f, values[f]) is None:
            return False
    if values.get("issue_date") is not None and norm("issue_date", values["issue_date"]) is None:
        return False
    return True


def doc_scores(val: pd.DataFrame, test: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Probabilité « champ juste » par champ, régression logistique (confiance modèle, confiance OCR)
    apprise sur la validation ; score du document = minimum sur ses champs."""

    def feats(df, j):
        f = FIELDS[j]
        return np.column_stack(
            [[c.get(f, 0.0) or 0.0 for c in df.confidence], [c.get(f, 0.0) or 0.0 for c in df.ocr_confidence]]
        )

    cv, ct = np.array(val.correct.tolist()), np.zeros((len(test), len(FIELDS)))
    sv = np.zeros((len(val), len(FIELDS)))
    for j in range(len(FIELDS)):
        y = cv[:, j]
        if y.all() or not y.any():
            sv[:, j] = ct[:, j] = float(y.mean())
            continue
        clf = LogisticRegression(C=10.0, max_iter=1000).fit(feats(val, j), y)
        sv[:, j] = clf.predict_proba(feats(val, j))[:, 1]
        ct[:, j] = clf.predict_proba(feats(test, j))[:, 1]
    return sv.min(axis=1), ct.min(axis=1)


def pick_threshold(score: np.ndarray, ok: np.ndarray, accept_ok: np.ndarray, target: float) -> float:
    """Seuil le plus bas qui donne au moins `target` de précision sur les documents acceptés."""
    for tau in np.unique(np.concatenate([np.linspace(0, 1, 201), 1 - np.logspace(-5, -2, 31)])):
        acc = (score >= tau) & accept_ok
        if acc.sum() >= 5 and ok[acc].mean() >= target:
            return float(tau)
    return np.inf


def hybrid(df: pd.DataFrame, model: str) -> pd.DataFrame:
    """Par pli : seuil choisi sur la validation (honnête) et sur le test (optimiste), appliqué au test."""
    rows = []
    sub = df[(df.model == model) & (df.protocol == "gabarits")]
    for fold, g in sub.groupby("fold"):
        val, test = g[g.role == "val"], g[g.role == "test"]
        sv, st = doc_scores(val, test)
        chk_v = val["values"].map(checks_ok).to_numpy()
        chk_t = test["values"].map(checks_ok).to_numpy()
        okv, okt = val.doc_ok.to_numpy(), test.doc_ok.to_numpy()
        for target in TARGETS:
            for how, tau in (
                ("validation", pick_threshold(sv, okv, chk_v, target)),
                ("test", pick_threshold(st, okt, chk_t, target)),
            ):
                acc = (st >= tau) & chk_t
                rows += [
                    {
                        "model": model,
                        "fold": fold,
                        "target": target,
                        "threshold_on": how,
                        "doc_id": d,
                        "template": t,
                        "accepted": a,
                        "doc_ok": o,
                    }
                    for d, t, a, o in zip(test.doc_id, test.template, acc, okt, strict=True)
                ]
    return pd.DataFrame(rows)


def auto_stats(h: pd.DataFrame) -> tuple[tuple, tuple]:
    automation = cluster_boot(h, lambda d: float(d.accepted.mean()))
    precision = cluster_boot(
        h, lambda d: float(d.loc[d.accepted, "doc_ok"].mean()) if d.accepted.any() else 1.0
    )
    return automation, precision


# --------------------------------------------------------------------------- figure
def generalisation_figure(test: pd.DataFrame, models: list[str], path: Path) -> None:
    """Factures entièrement justes, mêmes factures, maquette vue ou jamais vue (même style que le rapport 02)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ex = test[test.protocol == "exemplaires"]
    gab = test[test.protocol == "gabarits"]
    seen, unseen, lo_s, hi_s, lo_u, hi_u = [], [], [], [], [], []
    for m in models:
        a = ex[ex.model == m]
        b = gab[(gab.model == m) & gab.doc_id.isin(a.doc_id)]
        for frame, val, lo, hi in ((a, seen, lo_s, hi_s), (b, unseen, lo_u, hi_u)):
            v = cluster_boot(frame, doc_acc)
            val.append(v[0])
            lo.append(v[0] - v[1])
            hi.append(v[2] - v[0])
    fig, ax = plt.subplots(figsize=(8, 3.8))
    x = np.arange(len(models))
    ax.bar(x - 0.2, seen, 0.4, yerr=[lo_s, hi_s], capsize=3, label="Maquettes vues", color="#1f4e79")
    ax.bar(x + 0.2, unseen, 0.4, yerr=[lo_u, hi_u], capsize=3, label="Maquettes jamais vues", color="#d08c2b")
    ax.set_xticks(x, [NAMES[m] for m in models], fontsize=8)
    ax.set_ylabel("Factures entièrement justes")
    ax.set_ylim(0, 1.0)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.legend(fontsize=8)
    ax.set_title("FATURA : généralisation à une maquette inconnue, mêmes factures", fontsize=10)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160)
    plt.close(fig)


# --------------------------------------------------------------------------- rapport
def write_report(cfg: Config) -> Path:
    manifest = pd.read_parquet(OUT / "bronze" / "manifest.parquet")
    df = load(manifest)
    test = df[df.role == "test"]
    models = [m for m in NAMES if m in set(df.model)]
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True
    ).stdout.strip()
    ocr = pd.read_parquet(OUT / "silver" / "ocr")
    L = []
    w = L.append
    w("# 06. Jeu externe FATURA : gabarits jamais vus, seuils fixés hors du test\n")
    w(
        f"Commit `{commit}`, graine {cfg.seed}. FATURA (Limam, Dhiaf et Kessentini, 2023, CC BY 4.0) : "
        f"{len(manifest)} factures en anglais, {manifest.template.nunique()} gabarits × "
        f"{manifest.groupby('template').size().iloc[0]} exemplaires tirés au hasard (un quart du jeu). "
        f"Sept champs d'Invoicer (pas de SIRET ni de TVA intracommunautaire dans FATURA). Lecture Tesseract 5 "
        f"(`eng`) après agrandissement ×3 des images à 72 dpi : {ocr.seconds.mean():.2f} s par page.\n"
    )
    w("## Protocole\n")
    w(
        "- **Gabarits jamais vus** : validation croisée en 5 plis de 10 gabarits. Dans chaque pli, 32 gabarits "
        "servent à l'entraînement, 8 à la validation (choix des seuils), 10 au test. Chaque facture est prédite "
        "une fois, par un modèle qui n'a jamais vu son gabarit.\n"
        "- **Gabarits vus** : découpage d'origine des auteurs (protocole 1), restreint à notre quart.\n"
        "- **Incertitude** : intervalles à 95 % par bootstrap sur les gabarits (2 000 tirages), et non sur les "
        "documents, qui ne sont pas indépendants au sein d'un gabarit.\n"
        "- **Modèles** : règles écrites à la main (libellé + motif) ; XLM-R base (texte seul) ; LiLT-InfoXLM "
        "(texte + position). Même vocabulaire pour les deux modèles, plongements de mots gelés pour les deux "
        "(contrainte mémoire du Mac), 10 époques, une graine par pli.\n"
        "- **Vérité** : valeur extraite du texte annoté de chaque zone ; un champ absent du gabarit doit être "
        "laissé vide, et compte comme juste s'il l'est.\n"
    )
    w("## Exactitude, gabarits jamais vus\n")
    w("| Modèle | F1 par champ | Exactitude par champ | Exactitude document complet | Par pli (min – max) |")
    w("|---|---|---|---|---|")
    gab = test[test.protocol == "gabarits"]
    for m in models:
        g = gab[gab.model == m]
        per_fold = g.groupby("fold").doc_ok.mean()
        w(
            f"| {NAMES[m]} | {ci(cluster_boot(g, f1))} | {ci(cluster_boot(g, field_acc))} | "
            f"{ci(cluster_boot(g, doc_acc))} | {pct(per_fold.min())} – {pct(per_fold.max())} % |"
        )
    w("\n### Par champ (exactitude, gabarits jamais vus)\n")
    w("| Champ | " + " | ".join(NAMES[m] for m in models) + " |")
    w("|---|" + "---|" * len(models))
    for j, f in enumerate(FIELDS):
        cells = [pct(np.array(gab[gab.model == m].correct.tolist())[:, j].mean()) + " %" for m in models]
        w(f"| `{f}` | " + " | ".join(cells) + " |")
    w("\n## Gabarits vus contre jamais vus, sur les mêmes factures\n")
    ex = test[test.protocol == "exemplaires"]
    if not ex.empty:
        w(
            f"Les {ex.doc_id.nunique()} factures de test du protocole 1 sont aussi prédites, dans la validation "
            "croisée, par un modèle qui n'a pas vu leur gabarit : la comparaison est appariée.\n"
        )
        w("| Modèle | Gabarits vus | Jamais vus | Écart [IC 95 %] |")
        w("|---|---|---|---|")
        for m in models:
            a = ex[ex.model == m]
            b = gab[(gab.model == m) & gab.doc_id.isin(a.doc_id)]
            if a.empty or b.empty:
                continue
            d = paired_boot(a, b)
            w(
                f"| {NAMES[m]} | {pct(doc_acc(a))} % | {pct(doc_acc(b))} % | "
                f"{pct(d[0])} points [{pct(d[1])} ; {pct(d[2])}] |"
            )
        generalisation_figure(test, models, Path("reports/figures/06_fatura_generalisation.png"))
        w("\n![Généralisation FATURA](figures/06_fatura_generalisation.png)\n")
    w("\n## Comparaisons appariées (exactitude document complet, gabarits jamais vus)\n")
    w("| Comparaison | Écart [IC 95 %] | p bilatéral (bootstrap) |")
    w("|---|---|---|")
    pairs = [("lilt", "xlmr"), ("lilt", "rules"), ("xlmr", "rules")]
    for a, b in pairs:
        if a in models and b in models:
            d = paired_boot(gab[gab.model == a], gab[gab.model == b])
            w(f"| {NAMES[a]} − {NAMES[b]} | {pct(d[0])} points [{pct(d[1])} ; {pct(d[2])}] | {d[3]:.3f} |")
    w("\n## Avec nettoyage du libellé collé (règle ajoutée après examen des erreurs)\n")
    w(
        "Sur les gabarits « Bill to:Nom », Tesseract lit « to:Patrick » en un seul mot : le modèle renvoie la "
        "bonne zone, libellé compris. Une règle déterministe retire ce préfixe, pour tous les extracteurs. "
        "Elle a été écrite après avoir vu les erreurs : ces chiffres sont une borne haute.\n"
    )
    dfc = load(manifest, clean=True)
    gabc = dfc[(dfc.role == "test") & (dfc.protocol == "gabarits")]
    w("| Modèle | Exactitude document complet | Nom du client |")
    w("|---|---|---|")
    jc = FIELDS.index("client_name")
    for m in models:
        g = gabc[gabc.model == m]
        w(
            f"| {NAMES[m]} | {ci(cluster_boot(g, doc_acc))} | {pct(np.array(g.correct.tolist())[:, jc].mean())} % |"
        )
    if {"lilt", "xlmr"} <= set(models):
        d = paired_boot(gabc[gabc.model == "lilt"], gabc[gabc.model == "xlmr"])
        w(
            f"\nLiLT − XLM-R après nettoyage : {pct(d[0])} points [{pct(d[1])} ; {pct(d[2])}], p = {d[3]:.3f}.\n"
        )
    w("\n## Chaîne hybride : seuils fixés sur la validation\n")
    w(
        "Score d'un document = minimum, sur ses champs, de la probabilité d'être juste (régression logistique "
        "sur la confiance du modèle et celle de l'OCR, apprise sur les gabarits de validation), et contrôles de "
        "format. Le contrôle HT + TVA = TTC est inutilisable : il n'est vérifié sur aucune facture FATURA "
        "(remises et arrondis du générateur). La ligne « seuil choisi sur le test » montre ce qu'aurait annoncé "
        "le protocole de la version précédente.\n"
    )
    w("| Modèle | Cible | Seuil choisi sur | Sans intervention | Précision obtenue |")
    w("|---|---|---|---|---|")
    for m in [m for m in models if m != "rules"]:
        h = hybrid(df, m)
        for target in TARGETS:
            for how in ("validation", "test"):
                s = h[(h.target == target) & (h.threshold_on == how)]
                a, p = auto_stats(s)
                w(f"| {NAMES[m]} | {pct(target)} % | {how} | {ci(a)} | {ci(p)} |")
    w("\n## Temps\n")
    w("| Modèle | Entraînement par pli (min) | Inférence (s/page) |")
    w("|---|---|---|")
    for m in models:
        g = df[df.model == m]
        fit = g.groupby(["protocol", "fold"]).fit_seconds.first().mean() / 60
        w(f"| {NAMES[m]} | {fit:.1f} | {g.seconds.mean():.3f} |")
    w(
        "\n## Limites\n\n"
        "- FATURA est lui aussi généré : il répond à « tu as choisi la difficulté de tes gabarits », pas à "
        "« et sur de vraies factures ? ». Les libellés y varient peu (« Date », « Invoice Date », « TOTAL »).\n"
        "- Anglais seulement ; CamemBERT n'a donc pas été évalué ici.\n"
        "- Une graine par pli ; plongements gelés pour XLM-R et LiLT. L'entraînement complet et plusieurs "
        "graines sont prévus sur GPU.\n"
        "- Les règles ont été écrites en regardant les libellés des 50 gabarits : elles sont avantagées sur le "
        "protocole « jamais vus ».\n"
    )
    path = Path("reports/06_fatura.md")
    path.write_text("\n".join(L) + "\n")
    log.info("fatura.report", path=str(path))
    return path
