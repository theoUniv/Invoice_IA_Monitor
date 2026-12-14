#!/bin/zsh
# Surveille la nuit FATURA : si le script principal ne tourne plus alors qu'il reste des plis
# (18 fichiers attendus : 3 modèles × 6 découpages), on le relance. Jusqu'à 10 relances.
cd "${0:A:h}/.."
for n in $(seq 1 10); do
  while pgrep -f "scripts/fatura_night.sh" >/dev/null; do sleep 120; done
  done_n=$(ls data/fatura/gold/*__*__*.parquet 2>/dev/null | wc -l | tr -d ' ')
  [[ $done_n -ge 18 && -f reports/06_fatura.md ]] && exit 0
  echo "{\"event\": \"watchdog.restart\", \"n\": $n, \"done\": $done_n, \"t\": \"$(date -u +%FT%TZ)\"}" >> logs/fatura_train.log
  sleep 60
  nohup scripts/fatura_night.sh > /dev/null 2>&1 &
  sleep 30
done
