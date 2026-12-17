#!/bin/bash
# =======================================================
# bouchet_g4ndl.sh — mette G4NDL (i dati dei neutroni lenti di Geant4, ~1 GB
# compresso) a disposizione di un'immagine che e' stata costruita senza
# (wcsim_577dff2.sif: il Dockerfile salta G4NDL di serie). Serve alla fisica
# adronica di /wc/physics/neutroni (produzione LNGS con la pila,
# bouchet_lngs_pila.sh, 2026-12-17). L'immagine non si tocca: G4NDL si scarica
# in una cartella su Bouchet e i job la montano sopra la cartella vuota
# dell'immagine, con APPTAINER_BIND, come gia' si fa per il codice.
#
# Uso, sul nodo di login (scarica da cern.ch, ~5-15 minuti):
#   SIF=~/wcsim/wcsim_577dff2.sif bash bouchet_g4ndl.sh [cartella]
#     cartella: dove mettere G4NDL (di serie ~/wcsim/g4data)
# Legge dall'immagine nome, cartella, file e MD5 di G4NDL (l'elenco che la
# build di Geant4 ha scritto in geant4-config), scarica riprendendo i
# download interrotti, controlla l'MD5, scompatta, prova il montaggio e alla
# fine stampa la riga da aggiungere ad APPTAINER_BIND.
# Con SOLO_CONTROLLO=1 si ferma prima di scaricare (prova sul Mac).
# =======================================================
set -euo pipefail
: "${SIF:?manca SIF=<immagine .sif>}"
DEST=${1:-$HOME/wcsim/g4data}
URL=${G4DATA_URL:-https://cern.ch/geant4-data/datasets}
VOCE=$(apptainer exec "$SIF" bash -c 'grep -o "split( \"[^\"]*\"" "$(command -v geant4-config)" | head -1' \
       | sed 's/^split( "//; s/"$//' | tr ';' '\n' | grep '^G4NDL|' || true)
[ -n "$VOCE" ] || { echo "non trovo G4NDL nell'elenco dei dataset di geant4-config dell'immagine"; exit 1; }
IFS='|' read -r nome var dir file md5 <<< "$VOCE"
base=$(basename "$dir")
echo "G4NDL dell'immagine: $var = $dir ($file, md5 $md5)"
dentro=$(apptainer exec "$SIF" bash -c "ls -A '$dir' 2>/dev/null | head -1" || true)
if [ -n "$dentro" ]; then
  echo "nell'immagine $dir non e' vuota: G4NDL c'e' gia', non serve montarlo"; exit 0
fi
[ "${SOLO_CONTROLLO:-0}" = 1 ] && { echo "SOLO_CONTROLLO: scaricherei $URL/$file in $DEST e monterei $DEST/$base su $dir"; exit 0; }

mkdir -p "$DEST"
if [ -n "$(ls -A "$DEST/$base" 2>/dev/null)" ]; then
  echo "$DEST/$base c'e' gia': non riscarico"
else
  ok=0
  for t in $(seq 1 30); do
    rc=0
    curl -sS -L -f -C - --connect-timeout 30 -o "$DEST/$file" "$URL/$file" || rc=$?
    [ "$rc" = 0 ] && { ok=1; break; }
    [ "$rc" = 33 ] && rm -f "$DEST/$file"      # il server non riprende: si riparte da zero
    echo "  tentativo $t non riuscito (curl $rc), riprendo fra 10 s"; sleep 10
  done
  [ "$ok" = 1 ] || { echo "download di $file fallito"; exit 1; }
  echo "$md5  $DEST/$file" | md5sum -c --quiet - || { echo "MD5 sbagliato per $DEST/$file: cancellalo e rilancia"; exit 1; }
  tar xzf "$DEST/$file" -C "$DEST"
  rm -f "$DEST/$file"
  [ -n "$(ls -A "$DEST/$base" 2>/dev/null)" ] || { echo "$file non contiene $base"; exit 1; }
fi
echo "G4NDL in $DEST/$base ($(du -sh "$DEST/$base" | cut -f1))"
# prova del montaggio
n=$(apptainer exec --bind "$DEST/$base:$dir" "$SIF" bash -c "ls '$dir' | wc -l")
[ "$n" -gt 0 ] || { echo "il montaggio non funziona: $DEST/$base su $dir"; exit 1; }
echo "montaggio provato: $n voci in $dir"
echo
echo "Da aggiungere ad APPTAINER_BIND, in ogni shell da cui si lanciano prova e produzione (dopo quella del codice):"
echo "  export APPTAINER_BIND=\"\$APPTAINER_BIND,$DEST/$base:$dir\""
