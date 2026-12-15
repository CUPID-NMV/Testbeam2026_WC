#!/bin/bash
# Riferimenti sul Mac per la produzione della pila su Bouchet (2026-12-10): 4 pezzi di muoni (750) e 4 di gamma (250000)
# con le macro di bouchet_lastre.sh (pila_*_1mm), piu' due mini-MC della sorgente di fotoni (specchio 98% bagnato).
export CONDA_PREFIX=/opt/homebrew/Caskroom/miniforge/base/envs/geant4_env; export PATH=$CONDA_PREFIX/bin:$PATH
for f in $CONDA_PREFIX/etc/conda/activate.d/activate-geant4-data-*.sh; do . $f; done
R=/Users/benussi/Testbeam2026_WC_pannelli; D=$R/Analysis_lastra/mc_pila_bouchet_rif; P=$R/Analysis_lastra/bilancio_pila/mc
cd $R/build-arm64-lastra
gira() { local t0=$(date +%s); ./WCtestbeamSim single_estremita $1.mac > $1.log 2>&1 && [ -s $1.root ] && echo $(( $(date +%s) - t0 )) > $1.ok; echo "$(date +%H:%M:%S) $(basename $1): $( [ -f $1.ok ] && echo "fatto in $(cat $1.ok) s" || echo FALLITO)"; }
for m in $D/prova_lastra_pila_*_1mm/pezzo_*.mac $P/*_rifl0p98velo.mac; do gira ${m%.mac} & done
wait; echo finito
