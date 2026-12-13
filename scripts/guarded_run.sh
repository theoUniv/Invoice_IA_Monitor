#!/bin/zsh
# Exécute une commande longue sans mettre la machine en danger :
# - caffeinate empêche la veille ;
# - la mémoire libre est journalisée, et la commande est arrêtée proprement sous le seuil.
# Usage : scripts/guarded_run.sh <journal> <commande…>   (seuil : GEDBENCH_MIN_FREE_PCT, 12 par défaut)
log=$1; shift
min_free=${GEDBENCH_MIN_FREE_PCT:-12}
caffeinate -is "$@" >> "$log" 2>&1 &
pid=$!
while kill -0 $pid 2>/dev/null; do
  sleep 20
  free=$(memory_pressure -Q 2>/dev/null | awk '/free percentage/ {gsub("%","",$NF); print $NF}')
  echo "{\"event\": \"guard\", \"free_pct\": ${free:-null}, \"load\": \"$(sysctl -n vm.loadavg)\", \"t\": \"$(date -u +%FT%TZ)\"}" >> "$log"
  if [[ -n $free && $free -lt $min_free ]]; then
    echo "{\"event\": \"guard.stop\", \"free_pct\": $free}" >> "$log"
    # Hors terminal, zsh ne crée pas de groupe de processus : on descend l'arbre depuis la commande
    pkill -TERM -f 'gedbench --json-logs'
    pkill -TERM -f 'gedbench.fatura --json-logs'
    pkill -TERM -f 'pyspark.daemon'
    sleep 15
    pkill -KILL -f 'gedbench --json-logs'
    pkill -KILL -f 'gedbench.fatura --json-logs'
    kill -KILL $pid 2>/dev/null
  fi
done
wait $pid
code=$?
echo "{\"event\": \"guard.end\", \"exit\": $code}" >> "$log"
exit $code
