#!/bin/zsh
# Enchaîne entraînements, prédictions et rapport sur les factures réelles. Chaque étape terminée est sautée à la reprise.
# Arrêt propre si la mémoire libre passe sous GEDBENCH_MIN_FREE_PCT (12 % par défaut).
cd "${0:A:h}/.."
log=logs/reel_finetune.log
min_free=${GEDBENCH_MIN_FREE_PCT:-12}
etape() {
  caffeinate -is .venv/bin/python -m gedbench.reel.finetune --json-logs "$@" >> $log 2>&1 &
  local pid=$!
  while kill -0 $pid 2>/dev/null; do
    sleep 10
    local free=$(memory_pressure -Q 2>/dev/null | awk '/free percentage/ {gsub("%","",$NF); print $NF}')
    if [[ -n $free && $free -lt $min_free ]]; then
      echo "{\"event\": \"garde.arret\", \"libre_pct\": $free, \"etape\": \"$*\"}" >> $log
      pkill -TERM -P $pid; kill -TERM $pid 2>/dev/null
    fi
  done
  wait $pid
  local code=$?
  echo "{\"event\": \"etape.fin\", \"etape\": \"$*\", \"code\": $code}" >> $log
  return $code
}
etape entrainer camembert && etape entrainer lilt && etape predire && etape rapport
echo "{\"event\": \"chaine.fin\", \"code\": $?}" >> $log
