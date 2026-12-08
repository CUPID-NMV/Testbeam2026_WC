#!/bin/bash
#SBATCH --job-name=wcsim
#SBATCH --partition=day
#SBATCH --time=12:00:00
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --output=%x_%A_%a.slurm.log
# =======================================================
# bouchet_produci.sh — produzione Hall A (default single_pan3) su Bouchet, con
# l'immagine Apptainer della simulazione. Stessa logica di
# produzione_hallA/produci.sh: pezzi da PER_PEZZO eventi, semi per pezzo,
# un .ok per ogni pezzo finito; rilanciando si rifanno solo i pezzi
# mancanti. Qui ogni pezzo e' un elemento di un job array di SLURM.
#
# Uso, sul nodo di login (NON con sbatch: lo script calcola i pezzi e
# sottomette se stesso come array):
#   SIF=~/wcsim/wcsim_28c2c05.sif OUT=~/scratch/wcsim/gamma_24h \
#       bash bouchet_produci.sh <gamma|muoni> [ore] [eventi_per_pezzo]
#
# Variabili:
#   SIF        immagine .sif (obbligatoria)
#   OUT        cartella d'uscita (obbligatoria; meglio su scratch)
#   GEOMETRIA  primo argomento di wcsim (default single_pan3; es. pan1, pan3).
#              Deve esistere nell'immagine: lo script lo controlla, perche'
#              wcsim con un nome sconosciuto userebbe triple senza avvisare.
#              Le macro di muoni e gamma sono pensate per single_pan3 e per
#              pan1/pan3 (stessa posizione dei pannelli). Per il WC da solo
#              (single, single_estremita) vedi bouchet_lastre.sh: piano dei
#              muoni piu' piccolo con MAC_DOPO e il suo rate con RATE
#   OTTICA     true: ottica dei pannelli accesa (scintillazione, fibre, SiPM;
#              ~13 s per muone generato). Default false, come produci.sh
#   SEMI       base dei semi (default 10 gamma, 20 muoni: diversa da 1 e 2
#              di produci.sh sul Mac, cosi' le due produzioni sono
#              indipendenti e si possono sommare)
#   MAC_EXTRA  righe di macro prima di /run/initialize, come in produci.sh
#   MACRO_GAMMA macro dei gamma al posto di quella a righe
#   MACRO_MUONI macro dei muoni al posto di gun_muons_hallA.mac
#   RATE       eventi generati al secondo, al posto di quello della macro
#              (muoni: la riga "# Rate:" della macro; gamma: 20608 Hz, la
#              scatola dei pannelli). Obbligatorio se MAC_DOPO cambia il
#              piano o la scatola, o se MACRO_GAMMA ha un'altra scatola
#   MAC_DOPO   righe di macro DOPO la macro della sorgente e prima di
#              /run/beamOn (es. spostare o rimpicciolire il piano dei muoni)
#   MAXPAR     pezzi in esecuzione insieme (default 200)
#   SBATCH_EXTRA opzioni in piu' per sbatch, es. "--partition=week --time=1-00:00:00"
# =======================================================
set -u

if [ -z "${SLURM_ARRAY_TASK_ID:-}" ]; then
  # ---------- sottomissione, sul nodo di login ----------
  SORGENTE=${1:?sorgente: gamma o muoni}
  ORE=${2:-24}
  PER_PEZZO=${3:-5000000}
  : "${SIF:?manca SIF=<immagine .sif>}" "${OUT:?manca OUT=<cartella d uscita>}"
  [ -f "$SIF" ] || { echo "non trovo $SIF"; exit 1; }
  SIF=$(readlink -f "$SIF")
  GEOMETRIA=${GEOMETRIA:-single_pan3}
  apptainer exec "$SIF" grep -q "arg == \"$GEOMETRIA\"" /opt/wcsim/sim.cc || {
    echo "geometria sconosciuta per questa immagine: $GEOMETRIA (vedi /opt/wcsim/sim.cc nell'immagine)"; exit 1; }
  mkdir -p "$OUT"; OUT=$(readlink -f "$OUT")
  # Rilanciando nella stessa OUT la geometria deve essere la stessa dei pezzi gia' fatti
  if [ -f "$OUT/produzione.txt" ]; then
    PRIMA=$(awk '/^geometria/ {sub(",", "", $2); print $2}' "$OUT/produzione.txt")
    [ -z "$PRIMA" ] || [ "$PRIMA" = "$GEOMETRIA" ] || {
      echo "$OUT e' una produzione con geometria $PRIMA, non $GEOMETRIA: cambia OUT o GEOMETRIA"; exit 1; }
  fi
  case "$SORGENTE" in
    gamma) MACRO=${MACRO_GAMMA:-gun_gammas_background_righe_pannelli.mac}; RATE_MACRO=20608; BASE=${SEMI:-10} ;;
    muoni) MACRO=${MACRO_MUONI:-gun_muons_hallA.mac}
           RATE_MACRO=$(apptainer exec "$SIF" sed -n 's/^# Rate:.*= *\([0-9.eE+-]*\) Hz.*/\1/p' /opt/wcsim/$MACRO)
           BASE=${SEMI:-20} ;;
    *) echo "sorgente sconosciuta: $SORGENTE (gamma o muoni)"; exit 1 ;;
  esac
  apptainer exec "$SIF" test -f /opt/wcsim/$MACRO || { echo "nell'immagine non c'e' /opt/wcsim/$MACRO"; exit 1; }
  if [ -n "${RATE:-}" ]; then ORIGINE_RATE="dato con RATE"; else RATE=$RATE_MACRO; ORIGINE_RATE="dalla macro"; fi
  if [ -n "${MAC_DOPO:-}" ] && [ "$ORIGINE_RATE" = "dalla macro" ]; then
    echo "MAC_DOPO c'e' ma RATE no: se MAC_DOPO cambia il piano o la scatola, il rate della macro e' sbagliato. Dai RATE."; exit 1
  fi
  [ -n "$RATE" ] || { echo "non riesco a leggere il rate (apptainer exec $SIF funziona?)"; exit 1; }
  NTOT=$(python3 -c "print(round($RATE * $ORE * 3600))")
  NPEZZI=$(( (NTOT + PER_PEZZO - 1) / PER_PEZZO ))
  [ "$NPEZZI" -gt 0 ] || { echo "nessun pezzo da fare ($NTOT eventi)"; exit 1; }
  cat > "$OUT/produzione.txt" <<EOF
sorgente        $SORGENTE
macro           $MACRO
rate_Hz         $RATE ($ORIGINE_RATE)
ore             $ORE
eventi_totali   $NTOT
pezzi           $NPEZZI da $PER_PEZZO (l'ultimo il resto)
geometria       $GEOMETRIA, onlyActive
ottica_pannelli ${OTTICA:-false}
semi            base $BASE
immagine        $SIF
codice          $(apptainer exec "$SIF" cat /opt/wcsim/GIT_COMMIT)
sottomesso      $(date '+%Y-%m-%d %H:%M')
EOF
  [ -n "${MAC_EXTRA:-}" ] && printf 'macro_extra     %s\n' "$(printf '%s' "$MAC_EXTRA" | tr '\n' ';')" >> "$OUT/produzione.txt"
  [ -n "${MAC_DOPO:-}" ] && printf 'macro_dopo      %s\n' "$(printf '%s' "$MAC_DOPO" | tr '\n' ';')" >> "$OUT/produzione.txt"
  echo "$SORGENTE su $GEOMETRIA: $NTOT eventi ($ORE h a $RATE Hz) in $NPEZZI pezzi -> $OUT"
  export SIF OUT GEOMETRIA MACRO NTOT NPEZZI PER_PEZZO BASE MAC_EXTRA="${MAC_EXTRA:-}" MAC_DOPO="${MAC_DOPO:-}" OTTICA="${OTTICA:-false}"
  # shellcheck disable=SC2086
  sbatch --array=0-$((NPEZZI - 1))%${MAXPAR:-200} --export=ALL \
         --chdir="$OUT" ${SBATCH_EXTRA:-} "$(readlink -f "$0")"
  exit $?
fi

# ---------- un pezzo, sul nodo di calcolo ----------
k=$SLURM_ARRAY_TASK_ID
nome=$(printf "pezzo_%04d" "$k")
[ -f "$OUT/$nome.ok" ] && { echo "$nome gia' fatto"; exit 0; }
n=$PER_PEZZO
[ "$k" -eq $((NPEZZI - 1)) ] && n=$(( NTOT - PER_PEZZO * (NPEZZI - 1) ))
cat > "$OUT/$nome.mac" <<EOF
# geometria $GEOMETRIA (wcsim $GEOMETRIA $OUT/$nome.mac)
/random/setSeeds $(( BASE * 1000000 + k + 1 )) $(( 7919 + 31 * k ))
/control/verbose 0
/run/verbose 0
/wc/panel/optics ${OTTICA:-false}
/wc/output/onlyActive true
EOF
[ -n "$MAC_EXTRA" ] && printf '%s\n' "$MAC_EXTRA" >> "$OUT/$nome.mac"
cat >> "$OUT/$nome.mac" <<EOF
/analysis/setFileName $OUT/$nome
/run/initialize
/control/execute /opt/wcsim/$MACRO
EOF
[ -n "${MAC_DOPO:-}" ] && printf '%s\n' "$MAC_DOPO" >> "$OUT/$nome.mac"
echo "/run/beamOn $n" >> "$OUT/$nome.mac"
t0=$SECONDS
if apptainer exec --cleanenv --bind "$OUT" "$SIF" \
     wcsim "$GEOMETRIA" "$OUT/$nome.mac" > "$OUT/$nome.log" 2>&1; then
  touch "$OUT/$nome.ok"
  echo "$(date '+%m-%d %H:%M') $nome: $n eventi in $(( SECONDS - t0 )) s"
else
  echo "$(date '+%m-%d %H:%M') $nome: ERRORE, vedi $OUT/$nome.log"
  exit 1
fi
