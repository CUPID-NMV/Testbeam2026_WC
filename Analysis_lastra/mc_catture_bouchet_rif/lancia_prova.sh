#!/bin/bash
# Riferimenti sul Mac per la produzione delle catture su Bouchet (2026-12-16): la prova di docker/bouchet_lastre.sh,
# tale e quale, con apptainer e sbatch finti (finti/: /opt/wcsim -> il repository, build-arm64-lastra; gli elementi
# dell'array girano in sottofondo). 12 pezzi da ~11000 gamma; poi
#   ~/venvs/jupyter-global/bin/python docker/controlla_lastre.py Analysis_lastra/mc_catture_bouchet_rif/prova_lastra_*
R=/Users/benussi/Testbeam2026_WC_pannelli; D=$R/Analysis_lastra/mc_catture_bouchet_rif
touch $D/finti/immagine_finta.sif
cd $R && PATH=$D/finti:$PATH SIF=$D/finti/immagine_finta.sif BASE_OUT=$D bash docker/bouchet_lastre.sh prova \
  catture_fe_1mm catture_si_1mm catture_fe_2mm catture_si_2mm pila_catture_fe_1mm pila_catture_si_1mm
