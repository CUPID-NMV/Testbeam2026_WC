#!/bin/bash
# Gamma di cattura con il WC acceso (2026-12-03, prova col WC, ok dell'utente "vediamo che dice WC"): le macro di
# crea_macro_catture_capgam.py (lamiere d'acciaio e calcestruzzo del LNGS), con le impostazioni dei gamma della sala
# (gamma_6h_s7000): Cherenkov acceso, scintillazione delle fibre 7000 fotoni/MeV con l'etichetta d'origine (la resa si
# scala nella digitalizzazione), ottica dei pannelli spenta. 5 pezzi di acciaio e 4 di calcestruzzo da 300 mila gamma.
# Dopo: digit_catture_wc.sh (digitalizzazione e cariche v2, come i pannelli uniformi).
set +u
export CONDA_PREFIX=/opt/homebrew/Caskroom/miniforge/base/envs/geant4_env; export PATH=$CONDA_PREFIX/bin:$PATH
for f in $CONDA_PREFIX/etc/conda/activate.d/activate-geant4-data-*.sh; do . $f; done
R=/Users/benussi/Testbeam2026_WC_pannelli
cd $R/build-arm64
s=0
for spec in acciaio:5 calcestruzzo_lngs:4; do
  src=${spec%%:*}; n=${spec##*:}
  D=$R/data/produzione_hallA/catture_wc_$src; mkdir -p $D
  for k in $(seq 0 $((n - 1))); do
    s=$((s + 1)); P=$(printf "pezzo_%04d" $k)
    [ -f $D/$P.ok ] && continue
    cat > $D/$P.mac <<MAC
/random/setSeeds $((7500007 + 1000 * s)) $((104761 + 17 * s))
/control/verbose 0
/run/verbose 0
/wc/panel/optics false
/wc/output/onlyActive true
/wc/fiber/scintYield 7000
/wc/output/photonOrigin true
/analysis/setFileName $D/$P
/run/initialize
/control/execute $R/gun_gammas_cattura_$src.mac
/run/beamOn 300000
MAC
    ( ./WCtestbeamSim single_pan3 $D/$P.mac > $D/$P.log 2>&1 && touch $D/$P.ok ) &
  done
done
wait
echo "$(date '+%H:%M:%S') tutto fatto: $(ls $R/data/produzione_hallA/catture_wc_*/*.ok | wc -l) pezzi"
grep -l Event0302 $R/data/produzione_hallA/catture_wc_*/*.log && echo "ATTENZIONE: istogramma GPS tagliato"
