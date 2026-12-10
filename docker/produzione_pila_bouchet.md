# Produzione su Bouchet: WC da solo con la lastra da 1 mm e la guida "a pila", 100 anni di muoni e 24 ore di gamma

Istruzioni per lanciare la produzione su Bouchet (SLURM, Apptainer). Sono scritte per chi la
esegue (Donatella e il suo assistente). E' la stessa procedura della produzione delle lastre
(`docker/produzione_lastre_bouchet.md`): stessi script, stessa statistica; cambiano solo i
nomi delle produzioni e il commit del codice.

## Perche'

Nella produzione delle lastre (`lastra_*`) la luce della lastra arriva al PMT con le fettine
"a caramella", che ruotano di 90 gradi. Il 10/12 nel MC e' entrata un'altra guida, la
**pila**: 18 strisce larghe 18 mm, piegate solo nello spessore e impilate sotto il PMT, senza
torsione. Con 1 mm e' la guida migliore, e soprattutto regge l'acqua fra la plastica e lo
specchio dell'incarto: con un velo d'acqua la caramella perde x0.44 della luce, la pila x0.77.
Questa produzione e' la pila nella configurazione che si potrebbe costruire **senza tenere
l'aria sotto l'incarto**.

## Parametri

Tutto e' fissato in `docker/bouchet_lastre.sh` (nomi `pila_muoni_1mm` e `pila_gamma_1mm`):
non serve passare altro.

| produzione | sorgente | eventi | pezzi | semi | CPU (stima) | disco |
|---|---|---|---|---|---|---|
| `lastra_pila_muoni_1mm` | 100 anni di muoni di Hall A (angoli AGATA, `gun_muons_hallA.mac`) sul piano del WC da solo, 6.4057e-4 Hz | 2021500 | 203 da 10000 | base 44 | ~280 h | ~4.5 GB |
| `lastra_pila_gamma_1mm` | 24 ore di gamma a righe di Hall A (`gun_gammas_background_righe.mac`, scatola del WC), 13832 Hz | 1.195e9 | 299 da 4e6 | base 45 | ~370 h | ~8 GB |

- **Geometria** `single_estremita` (il WC da solo, senza pannelli). Lastra di EJ-286 da 1 mm
  sul fondo, curva 15 mm, **guida a pila** col ventaglio su tutta l'altezza
  (`/wc/lastra/guida pila`, `/wc/lastra/ventaglioPila tutto`), PMT H13543 18 x 18 mm,
  rivestimento Teflon.
- **Specchio R 98% con un velo d'acqua** fra plastica e specchio (`/wc/lastra/riflettivita
  0.98`, `/wc/lastra/veloSpecchio acqua`), su strisce e bordi della lastra.
- **Scintillazione della lastra a 1000 fotoni/MeV**, con l'origine di ogni fotone
  (`/wc/output/photonOrigin true`): in analisi si riscala a 0-1000. E' gia' nello script.
- **Tempi**: sul Mac, nelle stesse condizioni, la pila gira ~2.6 volte piu' veloce della caramella (meno volumi
  nella tanica). Dalla prova delle lastre su Bouchet (caramella 1 mm: muoni 1.3 s, gamma 2.7 ms per evento) ci si
  aspetta per la pila **muoni ~0.5 s per muone** (10000 = ~1.4 ore) e **gamma ~1.1 ms per gamma** (4e6 = ~1.2 ore).
  Pezzi dentro le 12 ore del job con largo margine. **Totale ~650 ore di CPU, ~12 GB.**

## Regole

- Non modificare macro, script o immagine. Non cambiare parametri.
- Gli script si lanciano con `bash`, sul nodo di login. **Non con `sbatch`.**
- Niente commit o push sul repository: e' pubblico.
- Prima la prova (punto 2), e il risultato del controllo a Luigi, poi la produzione.
- La produzione delle lastre (`lastra_muoni_*`, `lastra_gamma_*`) non si tocca: se va ancora
  rilanciata, si rilancia col suo commit e il suo `APPTAINER_BIND`, non con questo.

## 1. Il codice (il commit indicato da Luigi)

```bash
cd ~/Testbeam2026_WC && git fetch origin && git checkout pannelli && git merge --ff-only origin/pannelli
C=$(git rev-parse --short HEAD); echo $C      # deve essere il commit indicato da Luigi
```

Poi, come per le lastre (strada B: compilare il commit dentro l'immagine `577dff2`), in una
sessione interattiva:

```bash
salloc --cpus-per-task=4 --mem=8G --time=1:00:00
cd ~/Testbeam2026_WC && SIF=~/wcsim/wcsim_577dff2.sif bash docker/bouchet_compila.sh $C
```

e **in ogni shell da cui si lanciano prova e produzione**:

```bash
export APPTAINER_BIND=$HOME/wcsim/codice_$C:/opt/wcsim
SIF=~/wcsim/wcsim_577dff2.sif
apptainer exec $SIF cat /opt/wcsim/GIT_COMMIT     # deve dire $C
```

## 2. Prova: 2 pezzi piccoli per produzione (~10-20 minuti)

```bash
cd ~/Testbeam2026_WC
SIF=$SIF BASE_OUT=~/scratch/wcsim bash docker/bouchet_lastre.sh prova pila_muoni_1mm pila_gamma_1mm
```

Crea `~/scratch/wcsim/prova_lastra_pila_{muoni,gamma}_1mm/`: 553 muoni (10 giorni) e 199181
gamma (14 s), 2 pezzi ciascuno. Quando i `.ok` sono 4:

```bash
ls ~/scratch/wcsim/prova_lastra_pila_*/*.ok | wc -l           # 4
grep -l "G4Exception" ~/scratch/wcsim/prova_lastra_pila_*/pezzo_*.log | head   # solo avvisi (Analysis_W001): ok
python3 docker/controlla_lastre.py ~/scratch/wcsim/prova_lastra_pila_*
```

`controlla_lastre.py` stampa i numeri della prova e quelli del Mac (con queste stesse macro: muoni 188 fotoni
per PMT per muone nell'acqua, gamma 14803 eventi e 120126 fotoni per 1e6). Accordo atteso: entro
~20-30% per i muoni, ~5% per i gamma. Zeri, un fattore 2, o un tempo per pezzo molto diverso
da quello del Mac: fermarsi e mandare a Luigi l'uscita di `controlla_lastre.py` e un log.

## 3. Produzione

Stessa shell (con `APPTAINER_BIND`):

```bash
cd ~/Testbeam2026_WC
SIF=$SIF BASE_OUT=~/scratch/wcsim bash docker/bouchet_lastre.sh produzione pila_muoni_1mm pila_gamma_1mm
```

Sottomette 2 job array (203 + 299 pezzi), al massimo 100 pezzi alla volta per produzione.

- Stato: `squeue --me`; pezzi finiti: `ls ~/scratch/wcsim/lastra_pila_*/*.ok | wc -l` (alla fine 502).
- Pezzi falliti o fuori tempo: rilanciare lo stesso comando, rifa' solo i pezzi senza `.ok`.
- Controllo a meta' strada: `python3 docker/controlla_lastre.py ~/scratch/wcsim/lastra_pila_*`.

## 4. Unire e mandare

```bash
for d in ~/scratch/wcsim/lastra_pila_*; do python3 ~/Testbeam2026_WC/docker/unisci_pezzi.py $d; done
```

Scrive `lastra_pila_muoni_1mm_unito.root` e `lastra_pila_gamma_1mm_unito.root`. Da mandare a
Luigi i due `_unito.root` con i loro `produzione.txt`. I pezzi originali restano dove sono
finche' Luigi non conferma.
