#!/bin/bash
# 2026-11-30: ridigitalizzazione delle produzioni MC con l'istante del trigger dei PMT per molteplicita'
# (--tx-pmt-molteplicita, tempi_trigger.npz di parametri_tx_pmt_20261130 da "digit_daq.py tempi_pmt").
# Stessi parametri (parametri.json della produzione vecchia) e stessi semi: cambia solo la posizione della finestra
# negli eventi col trigger dei PMT. Uscite: <produzione>_tx1.
set -e
cd "$(dirname "$0")"
PY=~/venvs/jupyter-global/bin/python
D=../data/produzione_hallA
TX=$D/parametri_tx_pmt_20261130/tempi_trigger.npz
prepara () {   # cartella dei parametri: parametri.json della produzione + tempi_trigger.npz nuovo
  mkdir -p $D/parametri_tx1/$1; cp $D/$1/parametri.json $D/parametri_tx1/$1/; cp $TX $D/parametri_tx1/$1/
}
buio () {      # $1 produzione, $2 prefisso
  prepara $1
  S=$($PY -c "import json;print(json.load(open('$D/$1/parametri.json'))['buio_pmt']['spettro'])")
  $PY -I digit_daq.py buio $D/${1}_tx1 --parametri $D/parametri_tx1/$1 --spettro $S --durata 21600 --processi 9 \
      --prefisso ${2}_tx1__54-0V_ --tx-pmt-molteplicita > $D/${1}_tx1.log 2>&1
}
campione () {  # $1 produzione, $2 rate
  prepara $1
  C=$($PY -c "import json;print(json.load(open('$D/$1/parametri.json'))['campione'])")
  $PY -I digit_daq.py campione $D/${1}_tx1 $C --parametri $D/parametri_tx1/$1 --rate $2 --luce mappa --processi 9 \
      --prefisso MC_${1#daq_}_tx1__54-0V_ --tx-pmt-molteplicita > $D/${1}_tx1.log 2>&1
}
buio daq_buio_pmt_6h_20261125acq MC_buio_pmt_6h_acq;                                   echo "fatto buio acq"
buio daq_buio_pmt_6h_20261119b MC_buio_pmt_6h_b;                                       echo "fatto buio 19b"
campione daq_muoni_1anno_agata_s7000_S043P15t70_luceLNF_eff1119_f1124_spe1125_acq023 0.001379; echo "fatto muoni acq023"
campione daq_muoni_1anno_agata_s7000_S043P15t70_luceLNF_eff1119 0.001379;             echo "fatto muoni 20/11"
campione daq_gamma_6h_s7000_S043P15t70_luceLNF_eff1119_f1124_spe1125_acq023 20608;     echo "fatto gamma acq023"
campione daq_gamma_6h_s7000_S043P15t70_luceLNF_eff1119 20608;                          echo "fatto gamma 20/11"
echo "TUTTO FATTO"
