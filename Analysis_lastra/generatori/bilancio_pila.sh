#!/bin/bash
# Bilancio della guida a PILA, con gli stessi mini-MC del bilancio della caramella (bilancio_guida.sh, 10/12 mattina).
# Utente, 2026-12-10: "mettila nel MC e fai i test che abbiamo fatto questa mattina anche per la pila e confrontiamo i
# risultati". Stessa configurazione (EJ-286 sul fondo, curva 15 mm, specchio R 0.90 con velo d'aria, PMT H13543,
# Teflon, scintillazione della lastra spenta), ma /wc/lastra/guida pila al posto delle fettine a caramella:
#  - "pila": la pila disegnata (S nello spessore in 28 mm, poi il ventaglio nel piano): TUTTE le varianti di stamattina;
#  - "pilaalta": ventaglio su tutta l'altezza (/wc/lastra/ventaglioPila tutto, strati alternati): le varianti che
#    riguardano la guida (base, velo d'acqua, senza specchio, strisce ruvide, specchio 0.98), la curva e i muoni.
# Uscite in Analysis_lastra/bilancio_pila/mc/<guida>_<nome>.root (+ .log, .catena.csv per i muoni, .ok alla fine).
#
#   bash bilancio_pila.sh [processi in parallelo, di serie 8]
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
LAVORI=$OUT/lavori.txt
: > $LAVORI
VAR_TUTTE=("base|" "rug0p5|/wc/lastra/rugosita 0.5" "rug1|/wc/lastra/rugosita 1" "rug2|/wc/lastra/rugosita 2"
           "rug3|/wc/lastra/rugosita 3" "perd0p0005|/wc/lastra/perditaRiflessione 0.0005"
           "perd0p001|/wc/lastra/perditaRiflessione 0.001" "perd0p002|/wc/lastra/perditaRiflessione 0.002"
           "perd0p005|/wc/lastra/perditaRiflessione 0.005" "veloacqua|/wc/lastra/veloSpecchio acqua"
           "nude|/wc/lastra/riflettente false" "rugfet1|/wc/lastra/rugositaFettine 1"
           "rugfet3|/wc/lastra/rugositaFettine 3" "rifl0p98|/wc/lastra/riflettivita 0.98")
VAR_GUIDA=("base|" "veloacqua|/wc/lastra/veloSpecchio acqua" "nude|/wc/lastra/riflettente false"
           "rugfet1|/wc/lastra/rugositaFettine 1" "rugfet3|/wc/lastra/rugositaFettine 3" "rifl0p98|/wc/lastra/riflettivita 0.98")
VAR_MU=("veloacqua|/wc/lastra/veloSpecchio acqua" "rug1|/wc/lastra/rugosita 1" "perd0p001|/wc/lastra/perditaRiflessione 0.001")
for g in pila pilaalta; do
  if [ $g = pila ]; then guida="/wc/lastra/guida pila;/wc/lastra/ventaglioPila sopraS"; var=("${VAR_TUTTE[@]}")
  else guida="/wc/lastra/guida pila;/wc/lastra/ventaglioPila tutto"; var=("${VAR_GUIDA[@]}"); fi
  for t in 1 2; do
    for v in "${var[@]}"; do
      echo "${g}_fotoni_lastra_s${t}mm_${v%%|*}|gun_fotoni_lastra.mac|$NFOT|$t|$guida;${v#*|}" >> $LAVORI
    done
    echo "${g}_fotoni_curva_s${t}mm_base|gun_fotoni_curva.mac|$NFOT|$t|$guida" >> $LAVORI
    echo "${g}_muoni_s${t}mm_base|gun_muons_verticali_wc.mac|$NMU|$t|$guida" >> $LAVORI
    if [ $g = pila ]; then
      for v in "${VAR_MU[@]}"; do
        echo "${g}_muoni_s${t}mm_${v%%|*}|gun_muons_verticali_wc.mac|$NMUV|$t|$guida;${v#*|}" >> $LAVORI
      done
    fi
  done
done
# prima i muoni (i lavori piu' lunghi), poi il resto
{ grep "_muoni_" $LAVORI | sort -r; grep -v "_muoni_" $LAVORI | sort -r; } > $LAVORI.tmp && mv $LAVORI.tmp $LAVORI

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
