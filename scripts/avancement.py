"""Affiche une ligne d'avancement à partir des événements JSON de logs/reel_finetune.log.

Usage : avancement.py <log> <octet_de_depart> <etape>
Ne lit que les événements écrits depuis le début de l'étape en cours.
"""
import json
import sys

NOMS = {"camembert": "CamemBERT", "lilt": "LiLT"}


def duree(s):
    s = int(max(s, 0))
    h, m = divmod(s // 60, 60)
    return f"{h} h {m:02d} min" if h else f"{m} min {s % 60:02d} s"


def barre(frac, largeur=28):
    plein = int(round(frac * largeur))
    return "█" * plein + "░" * (largeur - plein)


def main():
    log, depart, etape = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    epoques, dernier_pas, perte, pred, deja = 10, None, None, None, False
    with open(log, "rb") as f:
        f.seek(depart)
        for ligne in f:
            try:
                e = json.loads(ligne)
            except ValueError:
                continue
            ev = e.get("event")
            if ev == "reel.entrainement.debut":
                epoques = e.get("epoques", epoques)
            elif ev == "token_clf.step":
                dernier_pas = e
            elif ev == "token_clf.epoch":
                perte = e
            elif ev == "reel.prediction":
                pred = e
            elif ev == "reel.entrainement.deja_fait":
                deja = True
    if deja:
        print(f"{etape} : déjà fait, étape sautée")
    elif dernier_pas:
        p = dernier_pas
        nom = NOMS.get(p.get("arch"), p.get("arch"))
        ep, lot, total = p["epoch"], p["batch"], p["of"]
        fait = (ep - 1) * total + lot
        frac = fait / (epoques * total)
        par_lot = p["seconds"] / lot if lot else 0
        reste = (epoques * total - fait) * par_lot
        txt = f"{nom} {barre(frac)} {frac:5.1%}  époque {ep}/{epoques}, lot {lot}/{total}"
        if perte:
            txt += f", perte {perte['loss']:.3f}"
        txt += f"  reste ~{duree(reste)}"
        print(txt)
    elif pred:
        frac = pred["fait"] / pred["sur"] if pred["sur"] else 0
        print(f"Prédiction ({pred['methode']}) {barre(frac)} {frac:5.1%}  {pred['fait']}/{pred['sur']} factures")
    else:
        print(f"{etape} : démarrage…")


if __name__ == "__main__":
    main()
