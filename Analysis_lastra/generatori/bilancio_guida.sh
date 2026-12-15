#!/bin/bash
# Bilancio della guida di luce lastra -> curva -> fettine -> PMT (2026-12-10). Utente: "ok" alla lista delle modifiche
# al MC (ntupla Destino, sorgente di fotoni nella lastra, rugosita', perdita a ogni urto, velo d'acqua sotto lo
# specchio), poi mini-MC. Configurazione di partenza = quella delle produzioni (notte del 5/12 e Bouchet): EJ-286 sul
# fondo, curva 15 mm, fettine a caramella da 4.5 mm, raggi 10 mm, specchio R 0.90 con velo d'aria, PMT H13543,
# rivestimento Teflon. Scintillazione della lastra spenta (qui interessa il trasporto).
#
# Sorgenti:
#  - fotoni: gun_fotoni_lastra.mac (spettro d'emissione dell'EJ-286, isotropi, uniformi nella lastra piana) e
#    gun_fotoni_curva.mac (solo nella curva del lato +X);
#  - muoni: gun_muons_verticali_wc.mac (10 GeV, verticali, uniformi sull'acqua), con la catena ottica per evento.
# Uscite in Analysis_lastra/bilancio_guida/mc/<nome>.root (+ .log, .catena.csv per i muoni, .ok alla fine).
#
#   bash bilancio_guida.sh [processi in parallelo, di serie 9]
set +u
export CONDA_PREFIX=/opt/homebrew/Caskroom/miniforge/base/envs/geant4_env; export PATH=$CONDA_PREFIX/bin:$PATH
for f in $CONDA_PREFIX/etc/conda/activate.d/activate-geant4-data-*.sh; do . $f; done
NP=${1:-9}
R=/Users/benussi/Testbeam2026_WC_pannelli
B=$R/build-arm64-lastra
OUT=$R/Analysis_lastra/bilancio_guida/mc
mkdir -p $OUT
NFOT=100000      # fotoni per configurazione
NMU=500          # muoni verticali, configurazione di partenza
NMUV=300         # muoni verticali, varianti

# lavoro: nome | sorgente | eventi | spessore | righe di macro in piu' (separate da ";")
LAVORI=$OUT/lavori.txt
: > $LAVORI
for t in 1 2; do
  for v in "base|" "rug0p5|/wc/lastra/rugosita 0.5" "rug1|/wc/lastra/rugosita 1" "rug2|/wc/lastra/rugosita 2" \
           "rug3|/wc/lastra/rugosita 3" "perd0p0005|/wc/lastra/perditaRiflessione 0.0005" \
           "perd0p001|/wc/lastra/perditaRiflessione 0.001" "perd0p002|/wc/lastra/perditaRiflessione 0.002" \
           "perd0p005|/wc/lastra/perditaRiflessione 0.005" "veloacqua|/wc/lastra/veloSpecchio acqua" \
           "nude|/wc/lastra/riflettente false" "rugfet1|/wc/lastra/rugositaFettine 1" \
           "rugfet3|/wc/lastra/rugositaFettine 3" "rifl0p98|/wc/lastra/riflettivita 0.98"; do
    echo "fotoni_lastra_s${t}mm_${v%%|*}|gun_fotoni_lastra.mac|$NFOT|$t|${v#*|}" >> $LAVORI
  done
  echo "fotoni_curva_s${t}mm_base|gun_fotoni_curva.mac|$NFOT|$t|" >> $LAVORI
  echo "muoni_s${t}mm_base|gun_muons_verticali_wc.mac|$NMU|$t|" >> $LAVORI
  for v in "veloacqua|/wc/lastra/veloSpecchio acqua" "rug1|/wc/lastra/rugosita 1" "perd0p001|/wc/lastra/perditaRiflessione 0.001"; do
    echo "muoni_s${t}mm_${v%%|*}|gun_muons_verticali_wc.mac|$NMUV|$t|${v#*|}" >> $LAVORI
  done
done
sort -r -o $LAVORI $LAVORI    # prima i muoni, che sono i lavori piu' lunghi

esegui() {
  IFS='|' read -r nome sorg n t extra <<< "$1"
  [ -f $OUT/$nome.ok ] && { echo "$nome: gia' fatto"; return; }
  seme=$(( $(echo -n "$nome" | cksum | cut -d' ' -f1) % 900000 + 1000 ))
  catena=""; [[ $nome == muoni_* ]] && catena="/wc/output/catenaFile $OUT/$nome.catena.csv"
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
/wc/lastra/guida fettine
/wc/lastra/larghezzaFettina 4.5
/wc/lastra/raggioCurva 15
/wc/lastra/altezzaRastrematura 0
/wc/lastra/raggioFettine 10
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
