#!/bin/bash
# Neutroni di Sala A col WC da solo e la lastra (2026-12-16, utente: "si, simula i neutroni anche con la lastra").
# Come Analysis_LNGS_dev/generatori/mc_neutroni_wc.sh (stesse sorgenti gun_neutroni_*.mac, stessa statistica, fisica
# adronica QGSP_BIC_HP con /wc/physics/neutroni, uscita Depositi/Catture), ma con la geometria delle produzioni delle lastre
# su Bouchet (single_estremita, onlyActive) e le loro impostazioni (macro_extra delle schede "produzione" dei file uniti):
#   caramella_1mm  lastra 1 mm, fettine a caramella, alluminio 90% con velo d'aria   (lastra_muoni_1mm, f3dc099)
#   pila_1mm       lastra 1 mm, pila, specchio 98% con velo d'acqua                   (lastra_pila_muoni_1mm, 72bb53a)
#   caramella_2mm  lastra 2 mm, fettine a caramella                                   (lastra_muoni_2mm, f3dc099)
# Con il suffisso _pan3 (2026-12-17, utente: "inserisci sia WC che i pannelli anche nei neutroni") la stessa lastra sopra
# i tre pannelli di Yale come al LNGS: geometria single_estremita_pan3 (= single_pan3 con la lastra al posto delle
# fibre), pannelli senza ottica (solo energia depositata, come nel passo B).
# Scintillazione della lastra prodotta a 1000 fotoni/MeV con l'etichetta d'origine (si riscala in analisi).
# La scatola delle sorgenti e' quella della sala (WC + pannelli): senza pannelli i neutroni la attraversano in aria;
# il rate in Hz resta phi/4 x A della scatola.
#   termici     0.01987 Hz   7 pezzi da 100000  = 1.12 anni
#   epitermici  0.03386 Hz  11 pezzi da 100000  = 1.03 anni
#   veloci      0.01582 Hz   5 pezzi da 100000  = 1.00 anni
#   muoni       1.343e-5 Hz  5 pezzi da 20000   = 236 anni   (neutroni dei muoni nella roccia, Mei & Hime)
# Binario: build-arm64-neutroni. Uscite in Analysis_lastra/neutroni/<conf>_<sorgente>/pezzo_NNNN.{root,log,ok}; poi
# dividi_eventi_tempo.py in <conf>_<sorgente>_divisi (la cattura arriva ~200 us dopo l'ingresso).
#   bash mc_neutroni_lastra.sh [processi in parallelo, di serie 8] [configurazioni, di serie le tre senza pannelli]
#   bash mc_neutroni_lastra.sh 8 "caramella_1mm_pan3 pila_1mm_pan3"     # con i pannelli
set +u
export CONDA_PREFIX=/opt/homebrew/Caskroom/miniforge/base/envs/geant4_env; export PATH=$CONDA_PREFIX/bin:$PATH
for f in $CONDA_PREFIX/etc/conda/activate.d/activate-geant4-data-*.sh; do . $f; done
R=/Users/benussi/Testbeam2026_WC_pannelli
B=$R/build-arm64-neutroni
OUT=$R/Analysis_lastra/neutroni
PAR=${1:-8}
CONFS=${2:-"caramella_1mm pila_1mm caramella_2mm"}
COMUNE="/wc/ottica/riflettore teflon;/wc/lastra/posizione fondo;/wc/lastra/riflettente true;/wc/lastra/materiale ej286;/wc/lastra/strisce 0;/wc/lastra/raggioCurva 15;/wc/lastra/altezzaRastrematura 0;/wc/lastra/scintillazione 1000"
lastra() {
  case ${1%_pan3} in
    caramella_1mm) echo "$COMUNE;/wc/lastra/spessore 1;/wc/lastra/guida fettine;/wc/lastra/larghezzaFettina 4.5;/wc/lastra/raggioFettine 10" ;;
    caramella_2mm) echo "$COMUNE;/wc/lastra/spessore 2;/wc/lastra/guida fettine;/wc/lastra/larghezzaFettina 4.5;/wc/lastra/raggioFettine 10" ;;
    pila_1mm) echo "$COMUNE;/wc/lastra/spessore 1;/wc/lastra/riflettivita 0.98;/wc/lastra/veloSpecchio acqua;/wc/lastra/incartoStrisce specchio;/wc/lastra/guida pila;/wc/lastra/ventaglioPila tutto;/wc/lastra/altezzaSPila 28" ;;
  esac
}
mkdir -p $OUT
LISTA=$(mktemp)
s=0
for conf in $CONFS; do
  for voce in termici:7:100000 epitermici:11:100000 veloci:5:100000 muoni:5:20000; do
    IFS=: read src npezzi nev <<< "$voce"
    D=$OUT/${conf}_$src; mkdir -p $D
    for ((k = 0; k < npezzi; k++)); do
      s=$((s + 1)); P=$(printf "pezzo_%04d" $k)
      case $conf in caramella_1mm) c=1 ;; pila_1mm) c=2 ;; caramella_2mm) c=3 ;; caramella_1mm_pan3) c=4 ;; pila_1mm_pan3) c=5 ;; caramella_2mm_pan3) c=6 ;; esac
      geom=single_estremita; [[ $conf == *_pan3 ]] && geom=single_estremita_pan3
      [ -f $D/$P.ok ] && continue
      cat > $D/$P.mac <<MAC
/random/setSeeds $((8500003 + 100000 * c + 1000 * s)) $((104759 + 17 * s + c))
/control/verbose 0
/run/verbose 0
/wc/physics/neutroni true
/wc/output/onlyActive true
/wc/output/neutroni true
/wc/output/photonOrigin true
$(lastra $conf | tr ';' '\n')
/analysis/setFileName $D/$P
/run/initialize
/process/had/particle_hp/verbose 0
/control/execute $R/gun_neutroni_$src.mac
/run/printProgress $((nev / 10))
/run/beamOn $nev
MAC
      echo "$D $P $geom" >> $LISTA
    done
  done
done
echo "$(date '+%H:%M:%S') pezzi da fare: $(wc -l < $LISTA), $PAR in parallelo"
cd $B
xargs -P $PAR -L 1 sh -c './WCtestbeamSim $2 $0/$1.mac > $0/$1.log 2>&1 && touch $0/$1.ok' < $LISTA
rm -f $LISTA
echo "$(date '+%H:%M:%S') Geant4 finito: $(ls $OUT/*/*.ok 2>/dev/null | wc -l) pezzi"
for conf in $CONFS; do
  for src in termici epitermici veloci muoni; do
    D=$OUT/${conf}_$src
    [ -f ${D}_divisi/diviso.txt ] && continue
    ~/venvs/jupyter-global/bin/python -I $R/Analysis_LNGS_dev/generatori/dividi_eventi_tempo.py $D ${D}_divisi > ${D}_divisi.log 2>&1 \
      && echo "$(date '+%H:%M:%S') diviso ${conf}_$src: $(tail -1 ${D}_divisi.log)"
  done
done
echo "$(date '+%H:%M:%S') tutto fatto"
