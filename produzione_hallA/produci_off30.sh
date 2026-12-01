#!/bin/bash
# 2026-11-30: ridigitalizzazione del MC con le soglie dei PMT a OFFSET 30 (run OR dal 30/11, LNGS__54-0V_0447-0479).
# Per ogni produzione: parametri.json della produzione (luce, scintillazione, singolo PE, librerie, semi invariati) con
#   soglia dei candidati PMT 75 conteggi, offset 30 e curva di efficienza del trigger dei PMT di daq_24h_lib1124off30
#   (stima del 26/11: A50 118 / 110, s 20 / 19; nei dati a offset 30 il 50% sta a ~100 / ~105 conteggi);
#   istanti del trigger misurati sulle run a offset 30 (parametri_tx_pmt_off30: tempi_pmt --rifai-tutti) con
#   --tx-pmt-molteplicita. Uscite: <produzione>_off30 (gamma e muoni dalle produzioni _tx2 di prima, buio dalle _tx1).
# Uso: ./produci_off30.sh [buio|tutto|tutto_senza_buio|gamma_resto]
set -e
cd "$(dirname "$0")"
PY=~/venvs/jupyter-global/bin/python
D=../data/produzione_hallA
TX=$D/parametri_tx_pmt_off30/tempi_trigger.npz
OFF=$D/daq_24h_lib1124off30/parametri.json
prepara () {   # $1 produzione di partenza: parametri.json + soglie, efficienza e istanti del trigger di offset 30
  mkdir -p $D/parametri_off30/$1
  $PY - "$D/$1/parametri.json" "$OFF" "$D/parametri_off30/$1/parametri.json" <<'PYEOF'
import json, sys
P = json.load(open(sys.argv[1])); O = json.load(open(sys.argv[2]))
P["soglia_conteggi"] = O["soglia_conteggi"]; P["offset"] = O["offset"]
P["efficienza_pmt"] = O["efficienza_pmt"]; P.pop("efficienza_pmt_file", None)
P.pop("tx_pmt_molteplicita", None)
P["nota"] = P.get("nota", "") + " | 2026-11-30: soglie dei PMT a offset 30 (soglia_conteggi, offset, efficienza_pmt da daq_24h_lib1124off30); istanti del trigger dalle run a offset 30 (parametri_tx_pmt_off30)"
json.dump(P, open(sys.argv[3], "w"), indent=1)
PYEOF
  cp $TX $D/parametri_off30/$1/
}
buio () {      # $1 produzione (buio), $2 prefisso
  prepara $1
  S=$($PY -c "import json;print(json.load(open('$D/$1/parametri.json'))['buio_pmt']['spettro'])")
  $PY -I digit_daq.py buio $D/${1%_tx1}_off30 --parametri $D/parametri_off30/$1 --spettro $S --durata 21600 --processi 9 \
      --prefisso ${2}_off30__54-0V_ --tx-pmt-molteplicita > $D/${1%_tx1}_off30.log 2>&1
}
campione () {  # $1 produzione (_tx2), $2 rate
  prepara $1
  C=$($PY -c "import json;print(json.load(open('$D/$1/parametri.json'))['campione'])")
  B=${1%_tx2}
  $PY -I digit_daq.py campione $D/${B}_off30 $C --parametri $D/parametri_off30/$1 --rate $2 --luce mappa --processi 9 \
      --prefisso MC_${B#daq_}_off30__54-0V_ --tx-pmt-molteplicita > $D/${B}_off30.log 2>&1
}
if [ "$1" != "tutto_senza_buio" ] && [ "$1" != "gamma_resto" ]; then
  buio daq_buio_pmt_6h_20261125acq_tx1 MC_buio_pmt_6h_acq;  echo "fatto buio acq023"
  buio daq_buio_pmt_6h_20261119b_tx1 MC_buio_pmt_6h_b;      echo "fatto buio 20/11"
fi
[ "$1" = "buio" ] && exit 0
if [ "$1" = "gamma_resto" ]; then   # ripresa dopo l'interruzione del 01/12 (i pezzi gia' fatti si riusano)
  campione daq_gamma_6h_s7000_S043P15t70_luceLNF_eff1119_tx2 20608;                      echo "fatto gamma 20/11 S043"
  campione daq_gamma_6h_s7000_S000P15t70_luceLNF_eff1119_f1124_spe1125_acq023_tx2 20608; echo "fatto gamma acq023 S000"
  campione daq_gamma_6h_s7000_S000P15t70_luceLNF_eff1119_tx2 20608;                      echo "fatto gamma 20/11 S000"
  echo "TUTTO FATTO"; exit 0
fi
for sc in S043 S000; do
  campione daq_muoni_1anno_agata_s7000_${sc}P15t70_luceLNF_eff1119_f1124_spe1125_acq023_tx2 0.001379; echo "fatto muoni acq023 $sc"
  campione daq_muoni_1anno_agata_s7000_${sc}P15t70_luceLNF_eff1119_tx2 0.001379;                     echo "fatto muoni 20/11 $sc"
done
for sc in S043 S000; do
  campione daq_gamma_6h_s7000_${sc}P15t70_luceLNF_eff1119_f1124_spe1125_acq023_tx2 20608; echo "fatto gamma acq023 $sc"
  campione daq_gamma_6h_s7000_${sc}P15t70_luceLNF_eff1119_tx2 20608;                     echo "fatto gamma 20/11 $sc"
done
echo "TUTTO FATTO"
