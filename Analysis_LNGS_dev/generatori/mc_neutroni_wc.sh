#!/bin/bash
# Neutroni di Sala A con l'ottica del WC accesa (2026-12-16, richiesta dell'utente "simula i neutroni con l'ottica accesa
# per il WC"). Come mc_neutroni.sh (passo B: fisica adronica QGSP_BIC_HP, uscita "Depositi"/"Catture", single_pan3,
# stesse sorgenti e stessa statistica), ma con le impostazioni dei gamma della sala (gamma_6h_s7000, mc_catture_wc.sh):
# Cherenkov acceso, scintillazione del nucleo delle fibre a 7000 fotoni/MeV con l'etichetta d'origine (resa e luce
# dell'acqua si scalano nella digitalizzazione), ottica dei pannelli spenta (luce dalla mappa).
# Niente muoni_agata: nel passo B i neutroni dei muoni nell'apparato fanno 4 catture in 10 anni, e il muone stesso
# accende il WC.
#   termici     0.01987 Hz   7 pezzi da 100000  = 1.12 anni
#   epitermici  0.03386 Hz  11 pezzi da 100000  = 1.03 anni
#   veloci      0.01582 Hz   5 pezzi da 100000  = 1.00 anni
#   muoni       1.343e-5 Hz  5 pezzi da 20000   = 236 anni   (neutroni dei muoni nella roccia, Mei & Hime)
# Binario: build-arm64-neutroni. Uscite in data/produzione_hallA/neutroni_wc_<sorgente>/pezzo_NNNN.{root,log,ok}.
# Dopo: dividi_eventi_tempo.py (un evento di Geant4 -> sotto-eventi separati nel tempo: la cattura arriva ~200 us dopo)
# e digit_neutroni_wc.sh.
#   bash mc_neutroni_wc.sh [processi in parallelo, di serie 8]
set +u
export CONDA_PREFIX=/opt/homebrew/Caskroom/miniforge/base/envs/geant4_env; export PATH=$CONDA_PREFIX/bin:$PATH
for f in $CONDA_PREFIX/etc/conda/activate.d/activate-geant4-data-*.sh; do . $f; done
R=/Users/benussi/Testbeam2026_WC_pannelli
B=$R/build-arm64-neutroni
PAR=${1:-8}
LISTA=$(mktemp)
s=0
for voce in termici:7:100000 epitermici:11:100000 veloci:5:100000 muoni:5:20000; do
  IFS=: read src npezzi nev <<< "$voce"
  D=$R/data/produzione_hallA/neutroni_wc_$src; mkdir -p $D
  for ((k = 0; k < npezzi; k++)); do
    s=$((s + 1)); P=$(printf "pezzo_%04d" $k)
    [ -f $D/$P.ok ] && continue
    cat > $D/$P.mac <<MAC
/random/setSeeds $((8300003 + 1000 * s)) $((104743 + 17 * s))
/control/verbose 0
/run/verbose 0
/wc/physics/neutroni true
/wc/panel/optics false
/wc/output/onlyActive true
/wc/output/neutroni true
/wc/fiber/scintYield 7000
/wc/output/photonOrigin true
/analysis/setFileName $D/$P
/run/initialize
/process/had/particle_hp/verbose 0
/control/execute $R/gun_neutroni_$src.mac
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
echo "$(date '+%H:%M:%S') tutto fatto: $(ls $R/data/produzione_hallA/neutroni_wc_*/*.ok | wc -l) pezzi su 28"
