#!/bin/bash
# Incarto delle strisce di Teflon (2026-12-10; utente: "procedi con il teflon"): /wc/lastra/incartoStrisce teflon,
# diffusore lambertiano dietro il velo d'aria (o d'acqua), al posto dello specchio speculare R 90%. Stessa sorgente di
# fotoni nella lastra del bilancio (10^5 per configurazione), per le tre guide (caramella come stamattina, pila, pila
# alta) e i due spessori: Teflon R 95% e 98%, e Teflon R 98% bagnato (/wc/lastra/veloSpecchio acqua).
# Uscite in Analysis_lastra/bilancio_pila/mc/<guida>_fotoni_lastra_s<t>mm_<variante>.root.
#
#   bash bilancio_teflon.sh [processi in parallelo, di serie 8]
set +u
export CONDA_PREFIX=/opt/homebrew/Caskroom/miniforge/base/envs/geant4_env; export PATH=$CONDA_PREFIX/bin:$PATH
for f in $CONDA_PREFIX/etc/conda/activate.d/activate-geant4-data-*.sh; do . $f; done
NP=${1:-8}
R=/Users/benussi/Testbeam2026_WC_pannelli
B=$R/build-arm64-lastra
OUT=$R/Analysis_lastra/bilancio_pila/mc
mkdir -p $OUT
NFOT=100000      # fotoni per configurazione (come stamattina)
NMU=500          # muoni verticali, configurazione di partenza
NMUV=300         # muoni verticali, varianti

# lavoro: nome | sorgente | eventi | spessore | righe di macro in piu' (separate da ";")
LAVORI=$OUT/lavori_teflon.txt
: > $LAVORI
for g in caramella pila pilaalta; do
  case $g in
    caramella) guida="/wc/lastra/guida fettine;/wc/lastra/larghezzaFettina 4.5;/wc/lastra/raggioFettine 10" ;;
    pila)      guida="/wc/lastra/guida pila;/wc/lastra/ventaglioPila sopraS" ;;
    pilaalta)  guida="/wc/lastra/guida pila;/wc/lastra/ventaglioPila tutto" ;;
  esac
  for t in 1 2; do
    for v in "teflon95|/wc/lastra/incartoStrisce teflon;/wc/lastra/riflettivitaTeflon 0.95" \
             "teflon98|/wc/lastra/incartoStrisce teflon;/wc/lastra/riflettivitaTeflon 0.98" \
             "teflon98velo|/wc/lastra/incartoStrisce teflon;/wc/lastra/riflettivitaTeflon 0.98;/wc/lastra/veloSpecchio acqua"; do
      echo "${g}_fotoni_lastra_s${t}mm_${v%%|*}|gun_fotoni_lastra.mac|$NFOT|$t|$guida;${v#*|}" >> $LAVORI
    done
  done
done

esegui() {
  IFS='|' read -r nome sorg n t extra <<< "$1"
  [ -f $OUT/$nome.ok ] && { echo "$nome: gia' fatto"; return; }
  seme=$(( $(echo -n "$nome" | cksum | cut -d' ' -f1) % 900000 + 1000 ))
  catena=""; [[ $nome == *_muoni_* ]] && catena="/wc/output/catenaFile $OUT/$nome.catena.csv"
  cat > $OUT/$nome.mac <<EOF
/control/verbose 0
/run/verbose 0
/random/setSeeds $seme 4242
/wc/ottica/riflettore teflon
/wc/lastra/spessore $t
/wc/lastra/posizione fondo
/wc/lastra/riflettente true
/wc/lastra/materiale ej286
/wc/lastra/strisce 0
/wc/lastra/raggioCurva 15
/wc/lastra/altezzaRastrematura 0
$(echo "$extra" | tr ';' '\n')
/wc/output/photonOrigin true
/wc/output/destinoFotoni true
$catena
/analysis/setFileName $OUT/$nome
/run/initialize
/control/execute $sorg
/run/beamOn $n
EOF
  local t0=$(date +%s)
  (cd $B && ./WCtestbeamSim single_estremita $OUT/$nome.mac > $OUT/$nome.log 2>&1) \
    && [ -s $OUT/$nome.root ] && echo "$(( $(date +%s) - t0 ))" > $OUT/$nome.ok
  echo "$(date +%H:%M:%S) $nome: $( [ -f $OUT/$nome.ok ] && echo "fatto in $(cat $OUT/$nome.ok) s" || echo FALLITO)"
}
export -f esegui; export OUT B
echo "$(wc -l < $LAVORI) lavori, $NP in parallelo"
tr '\n' '\0' < $LAVORI | xargs -0 -S 4096 -P $NP -I{} bash -c 'esegui "$@"' _ {}
echo "finiti: $(ls $OUT/*.ok | wc -l) su $(wc -l < $LAVORI)"
