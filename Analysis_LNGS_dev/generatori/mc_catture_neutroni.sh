#!/bin/bash
# Gamma da cattura di neutroni termici (2026-12-03, passo A, ok dell'utente): alluminio dell'housing dei pannelli, silicio
# e ferro delle pareti (macro di crea_macro_catture.py). single_pan3, ottica dei pannelli spenta, Cherenkov spento e
# scintillazione delle fibre a zero: qui conta solo l'energia depositata nei pannelli (verita'), e cosi' va ~60 volte piu'
# veloce. 3 pezzi da 5 milioni di gamma per sorgente.
set +u
export CONDA_PREFIX=/opt/homebrew/Caskroom/miniforge/base/envs/geant4_env; export PATH=$CONDA_PREFIX/bin:$PATH
for f in $CONDA_PREFIX/etc/conda/activate.d/activate-geant4-data-*.sh; do . $f; done
R=/Users/benussi/Testbeam2026_WC_pannelli
cd $R/build-arm64
s=0
for src in al_housing pareti_si pareti_fe; do
  D=$R/data/produzione_hallA/catture_$src; mkdir -p $D
  for k in 0 1 2; do
    s=$((s + 1)); P=$(printf "pezzo_%04d" $k)
    [ -f $D/$P.ok ] && continue
    cat > $D/$P.mac <<MAC
/random/setSeeds $((7100003 + 1000 * s)) $((104729 + 17 * s))
/control/verbose 0
/run/verbose 0
/wc/panel/optics false
/wc/output/onlyActive true
/wc/fiber/scintYield 0
/analysis/setFileName $D/$P
/run/initialize
/process/inactivate Cerenkov
/control/execute $R/gun_gammas_cattura_$src.mac
/run/beamOn 5000000
MAC
    ( ./WCtestbeamSim single_pan3 $D/$P.mac > $D/$P.log 2>&1 && touch $D/$P.ok ) &
  done
done
wait
echo "$(date '+%H:%M:%S') tutto fatto: $(ls $R/data/produzione_hallA/catture_*/*.ok | wc -l) pezzi"
