#!/bin/bash
# Riferimenti sul Mac per la produzione LNGS con la pila su Bouchet (2026-12-17): la prova di docker/bouchet_lngs_pila.sh,
# tale e quale, con apptainer e sbatch finti (finti/: /opt/wcsim -> il repository, build-arm64-neutroni; al massimo 8
# pezzi insieme). 13 produzioni x 2 pezzi; poi
#   ~/venvs/jupyter-global/bin/python docker/controlla_lngs_pila.py Analysis_lastra/mc_lngs_pila_rif/prova_lngs_pila_*
R=/Users/benussi/Testbeam2026_WC_pannelli; D=$R/Analysis_lastra/mc_lngs_pila_rif
touch $D/finti/immagine_finta.sif
export GETTONI=$D/finti/gettoni POSTI=8
rm -rf $GETTONI
cd $R && PATH=$D/finti:$PATH SIF=$D/finti/immagine_finta.sif BASE_OUT=$D bash docker/bouchet_lngs_pila.sh prova "$@"
