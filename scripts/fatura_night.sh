#!/bin/zsh
# Enchaîne OCR puis entraînements FATURA ; chaque étape reprend là où elle s'est arrêtée.
cd "${0:A:h}/.."
while pgrep -f "gedbench.fatura --json-logs prepare" >/dev/null; do sleep 30; done
scripts/guarded_run.sh logs/fatura_prepare.log .venv/bin/python -m gedbench.fatura --json-logs prepare || exit 1
for i in 1 2 3; do  # relance après un arrêt de la garde mémoire (les plis terminés sont sautés)
  scripts/guarded_run.sh logs/fatura_train.log .venv/bin/python -m gedbench.fatura --json-logs train && break
  sleep 60
done
.venv/bin/python -m gedbench.fatura --json-logs report >> logs/fatura_train.log 2>&1
