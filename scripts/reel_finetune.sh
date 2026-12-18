#!/bin/zsh
# Enchaîne entraînements, prédictions et rapport sur les factures réelles. Chaque étape terminée est sautée à la reprise.
# L'avancement (étape, époque, lot, temps restant) s'affiche dans le terminal toutes les 10 s.
# Arrêt propre si la mémoire libre passe sous GEDBENCH_MIN_FREE_PCT (12 % par défaut).
cd "${0:A:h}/.."
log=logs/reel_finetune.log
min_free=${GEDBENCH_MIN_FREE_PCT:-12}
etape() {
  local depart=$(stat -f %z $log 2>/dev/null || echo 0)
  local debut=$SECONDS
  print -P "%B▶ Étape : $*%b"
  caffeinate -is .venv/bin/python -m gedbench.reel.finetune --json-logs "$@" >> $log 2>&1 &
  local pid=$!
  while kill -0 $pid 2>/dev/null; do
    sleep 10
    printf "\r\033[K%s  (%s)" "$(.venv/bin/python scripts/avancement.py $log $depart "$*" 2>/dev/null)" "$(( (SECONDS - debut) / 60 )) min écoulées"
    local free=$(memory_pressure -Q 2>/dev/null | awk '/free percentage/ {gsub("%","",$NF); print $NF}')
    if [[ -n $free && $free -lt $min_free ]]; then
      printf "\r\033[K⚠ Mémoire libre à $free %%, arrêt de l'étape pour protéger le Mac\n"
      echo "{\"event\": \"garde.arret\", \"libre_pct\": $free, \"etape\": \"$*\"}" >> $log
      pkill -TERM -P $pid; kill -TERM $pid 2>/dev/null
    fi
  done
  wait $pid
  local code=$?
  echo "{\"event\": \"etape.fin\", \"etape\": \"$*\", \"code\": $code}" >> $log
  printf "\r\033[K"
  if (( code == 0 )); then echo "✔ $* terminé en $(( (SECONDS - debut) / 60 )) min"; else echo "✘ $* arrêté (code $code), voir $log"; fi
  return $code
}
etape entrainer camembert && etape entrainer lilt && etape predire && etape rapport
fin=$?
echo "{\"event\": \"chaine.fin\", \"code\": $fin}" >> $log
(( fin == 0 )) && echo "Terminé. Rapport : reports/real_finetune/rapport.md" || echo "Chaîne interrompue (code $fin), voir $log"
