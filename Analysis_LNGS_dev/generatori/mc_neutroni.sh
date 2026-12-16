#!/bin/bash
# Neutroni di Sala A nel MC (2026-12-16, passo B, ok dell'utente "Procedi con il passo B"): fisica adronica QGSP_BIC_HP
# (/wc/physics/neutroni true) e uscita "Depositi"/"Catture" (/wc/output/neutroni true), geometria single_pan3. Come le
# catture del passo A: ottica dei pannelli spenta, Cherenkov spento e scintillazione delle fibre a zero, qui conta
# l'energia nei pannelli (e nell'acqua), non la luce.
# Sorgenti (crea_macro_neutroni.py, rate = phi/4 x 73600 cm^2):
#   termici     0.01987 Hz   7 pezzi da 100000  = 1.12 anni
#   epitermici  0.03386 Hz  11 pezzi da 100000  = 1.03 anni
#   veloci      0.01582 Hz   5 pezzi da 100000  = 1.00 anni
#   muoni       1.343e-5 Hz  5 pezzi da 20000   = 236 anni   (neutroni dei muoni nella roccia, Mei & Hime)
#   muoni_agata 0.001379 Hz 10 pezzi da 43488   = 10 anni    (gun_muons_hallA.mac: i neutroni dei muoni nell'apparato)
# Binario: build-arm64-neutroni. Uscite in data/produzione_hallA/neutroni_<sorgente>/pezzo_NNNN.{root,log,ok}.
#   bash mc_neutroni.sh [processi in parallelo, di serie 10]
set +u
export CONDA_PREFIX=/opt/homebrew/Caskroom/miniforge/base/envs/geant4_env; export PATH=$CONDA_PREFIX/bin:$PATH
for f in $CONDA_PREFIX/etc/conda/activate.d/activate-geant4-data-*.sh; do . $f; done
R=/Users/benussi/Testbeam2026_WC_pannelli
B=$R/build-arm64-neutroni
PAR=${1:-10}
LISTA=$(mktemp)
s=0
for voce in termici:7:100000 epitermici:11:100000 veloci:5:100000 muoni:5:20000 muoni_agata:10:43488; do
  IFS=: read src npezzi nev <<< "$voce"
  D=$R/data/produzione_hallA/neutroni_$src; mkdir -p $D
  if [ "$src" = "muoni_agata" ]; then GUN=$R/gun_muons_hallA.mac; else GUN=$R/gun_neutroni_$src.mac; fi
  for ((k = 0; k < npezzi; k++)); do
    s=$((s + 1)); P=$(printf "pezzo_%04d" $k)
    [ -f $D/$P.ok ] && continue
    cat > $D/$P.mac <<MAC
/random/setSeeds $((8100003 + 1000 * s)) $((104729 + 17 * s))
/control/verbose 0
/run/verbose 0
/wc/physics/neutroni true
/wc/panel/optics false
/wc/output/onlyActive true
/wc/output/neutroni true
/wc/fiber/scintYield 0
/analysis/setFileName $D/$P
/run/initialize
/process/inactivate Cerenkov
/process/had/particle_hp/verbose 0
/control/execute $GUN
/run/printProgress $((nev / 10))
/run/beamOn $nev
MAC
    echo "$D $P" >> $LISTA
  done
done
echo "$(date '+%H:%M:%S') pezzi da fare: $(wc -l < $LISTA), $PAR in parallelo"
cd $B
xargs -P $PAR -L 1 sh -c './WCtestbeamSim single_pan3 $0/$1.mac > $0/$1.log 2>&1 && touch $0/$1.ok' < $LISTA
rm -f $LISTA
echo "$(date '+%H:%M:%S') tutto fatto: $(ls $R/data/produzione_hallA/neutroni_*/*.ok | wc -l) pezzi"
