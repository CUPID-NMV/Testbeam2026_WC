#!/bin/bash
# Produzione della notte 4-5 dicembre (utente: "procedi con entrambe le produzioni che ora vado a dormire"): lastra di
# EJ-286 da 1 mm sul fondo, curva 15 mm, fettine a caramella da 4.5 mm (raggi 10 mm), PMT H13543, specchio; scintillazione
# della lastra e delle fettine prodotta a 1000 fotoni/MeV con l'etichetta d'origine 5 (in analisi: 1 su 10 = 100
# fotoni/MeV, cioe' 100 volte meno di un PVT normale, come chiesto). Tre fasi in fila:
#   1. muoni AGATA di Hall A, 1 anno (20224 generati sul piano di 2.5 m^2, 55.4 al giorno), 8 x 2528;
#   2. gamma di cattura delle pareti (scatola del WC, flusso dal fit dei pannelli ~5e-7 /cm^2/s = 0.0247 Hz): Fe e Si,
#      4 x 50000 ciascuno;
#   3. gamma a righe di Hall A (limite superiore, caso pessimistico), 1 ora = 9 x 5.55e6 (13832 Hz), senza CSV della catena.
# Alla fine: il notebook d'analisi (crea_nb_produzione_notte.py), se esiste.
cd /Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra/generatori
C="POS=fondo MAT=ej286 RIFL=true GUIDA=fettine LARG=4.5 RB=15 HR=0 RF=10 SCI=1000"
L=../mc_fase1/notte_20261205.txt
echo "$(date '+%F %T') inizio" >> $L
env $C bash mc_fase1.sh muoni 1 2528 8 notte 10 > /dev/null 2>&1
echo "$(date '+%F %T') fase 1 (muoni) finita" >> $L
env $C CATENA=0 bash mc_fase1.sh cattfe 1 50000 4 notte 10 > /dev/null 2>&1 &
env $C CATENA=0 bash mc_fase1.sh cattsi 1 50000 4 notte 10 > /dev/null 2>&1 &
wait
echo "$(date '+%F %T') fase 2 (catture) finita" >> $L
env $C CATENA=0 bash mc_fase1.sh gamma 1 5550000 9 notte 10 > /dev/null 2>&1
echo "$(date '+%F %T') fase 3 (gamma a righe) finita" >> $L
if [ -f crea_nb_produzione_notte.py ]; then
  cd .. && ~/venvs/jupyter-global/bin/python generatori/crea_nb_produzione_notte.py >> mc_fase1/notte_20261205.txt 2>&1 && \
  ~/venvs/jupyter-global/bin/jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=7200 produzione_notte.ipynb >> mc_fase1/notte_20261205.txt 2>&1
  echo "$(date '+%F %T') notebook eseguito (codice $?)" >> mc_fase1/notte_20261205.txt
fi
