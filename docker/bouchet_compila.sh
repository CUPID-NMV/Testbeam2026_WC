#!/bin/bash
# =======================================================
# bouchet_compila.sh — compila un commit del ramo pannelli DENTRO un'immagine
# gia' esistente (es. wcsim_577dff2.sif), senza Docker e senza costruire
# un'immagine nuova. L'immagine da' Geant4 11.4.2, i dataset, cmake e il
# compilatore; il codice e le macro del commit stanno in una cartella su
# Bouchet che i job montano al posto di /opt/wcsim (APPTAINER_BIND).
#
# Uso (in una sessione interattiva, non sul nodo di login: la compilazione
# usa 4 core per qualche minuto):
#   salloc --cpus-per-task=4 --mem=8G --time=1:00:00
#   SIF=~/wcsim/wcsim_577dff2.sif bash bouchet_compila.sh <commit> [clone]
#     clone: il clone del repository (di serie ~/Testbeam2026_WC)
#
# Crea ~/wcsim/codice_<commit>/ con i sorgenti e le macro del commit (git
# archive: niente modifiche locali), build/ compilata nel container,
# GIT_COMMIT; prova single_estremita con 2 muoni; alla fine stampa la riga
# da esportare prima di bouchet_lastre.sh:
#   export APPTAINER_BIND=$HOME/wcsim/codice_<commit>:/opt/wcsim
# Con un'immagine costruita dal commit stesso (docker/costruisci.sh) questo
# script non serve.
# =======================================================
set -eu
C=${1:?commit (es. quello indicato in produzione_lastre_bouchet.md)}
CLONE=${2:-$HOME/Testbeam2026_WC}
: "${SIF:?manca SIF=<immagine .sif di base>}"
[ -f "$SIF" ] || { echo "non trovo $SIF"; exit 1; }
git -C "$CLONE" fetch origin
git -C "$CLONE" cat-file -e "$C^{commit}" || { echo "commit $C non trovato in $CLONE"; exit 1; }
C=$(git -C "$CLONE" rev-parse --short "$C")
DEST=$HOME/wcsim/codice_$C
[ -e "$DEST/build/WCtestbeamSim" ] && { echo "gia' compilato: $DEST"; }
mkdir -p "$DEST"
git -C "$CLONE" archive "$C" | tar -x -C "$DEST"
echo "$C (compilato dentro $(basename "$SIF"))" > "$DEST/GIT_COMMIT"
echo "Compilo $C in $DEST dentro $SIF ..."
apptainer exec --cleanenv --bind "$DEST:/opt/wcsim" "$SIF" bash -c \
  'cd /opt/wcsim && cmake -S . -B build -DCMAKE_BUILD_TYPE=Release > build.log 2>&1 && cmake --build build -j4 >> build.log 2>&1' \
  || { echo "ERRORE di compilazione: vedi $DEST/build.log"; exit 1; }
echo "Compilato. Prova: 2 muoni in single_estremita con la lastra da 1 mm ..."
mkdir -p "$DEST/prova"
cat > "$DEST/prova/prova.mac" <<EOF
/random/setSeeds 12345 6789
/wc/lastra/spessore 1
/wc/lastra/posizione fondo
/wc/lastra/riflettente true
/wc/lastra/materiale ej286
/wc/lastra/guida fettine
/wc/lastra/larghezzaFettina 4.5
/wc/lastra/raggioCurva 15
/wc/lastra/altezzaRastrematura 0
/wc/lastra/raggioFettine 10
/wc/output/photonOrigin true
/analysis/setFileName /opt/wcsim/prova/prova
/run/initialize
/control/execute /opt/wcsim/gun_muons_hallA.mac
/gps/pos/centre 0 0 200 mm
/gps/pos/halfx 960 mm
/gps/pos/halfy 650 mm
/run/beamOn 2
EOF
apptainer exec --cleanenv --bind "$DEST:/opt/wcsim" "$SIF" wcsim single_estremita /opt/wcsim/prova/prova.mac \
  > "$DEST/prova/prova.log" 2>&1 || { echo "ERRORE nella prova: vedi $DEST/prova/prova.log"; exit 1; }
[ -s "$DEST/prova/prova.root" ] || { echo "ERRORE: la prova non ha scritto prova.root (vedi $DEST/prova/prova.log)"; exit 1; }
grep -q "G4Exception" "$DEST/prova/prova.log" && grep -B1 -A4 "G4Exception" "$DEST/prova/prova.log" | grep -i "issued by\|Fatal" || true
echo
echo "Tutto a posto. Prima di bouchet_lastre.sh, nella stessa shell:"
echo "  export APPTAINER_BIND=$DEST:/opt/wcsim"
echo "  apptainer exec $SIF cat /opt/wcsim/GIT_COMMIT     # deve dire $C"
