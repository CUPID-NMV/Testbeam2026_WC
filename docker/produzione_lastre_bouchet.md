# Produzione su Bouchet: WC da solo con le lastre WLS (1 mm e 2 mm), 100 anni di muoni e 24 ore di gamma

Istruzioni per lanciare la produzione su Bouchet (SLURM, Apptainer). Sono scritte per chi la
esegue (Donatella e il suo assistente). I dettagli generali del container e dello script sono
in `docker/LEGGIMI.md`, ramo `pannelli`.

## Perche'

Per il WC si studia un readout senza fibre: una **lastra WLS di EJ-286 sul fondo della tanica**,
curvata in su alle due estremita', tagliata in **fettine "a caramella"** (4.5 mm di larghezza,
ruotate di 90 gradi e curvate) che portano la luce a un **PMT H13543 da 18 x 18 mm** allo stesso
posto dei PMT di oggi, sul coperchio. Geometria `single_estremita` del MC (codice in
`src/SingleModuleDetectorEstremita.cc`, piano e risultati in `PIANO_LASTRA_SCINTILLATORE.md`).

Sul Mac: 1 anno di muoni e 1 ora di gamma, solo con la lastra da 1 mm. La lastra da 1 mm da'
~44 PE per PMT sui muoni (4.6 volte le fibre di oggi); quella da 2 mm poco meno (~40), ma si
costruisce con meta' delle fettine. Il fondo dei gamma (Compton nella lastra e scintillazione
residua dell'EJ-286) cresce con lo spessore. Per scegliere fra 1 e 2 mm servono tanti muoni (la
distribuzione intera, code comprese) e tanti gamma (rate dei falsi fino a 1e-3 - 1e-4 Hz), per
**tutti e due** gli spessori.

## Parametri

Tutto e' fissato in `docker/bouchet_lastre.sh`: non serve passare altro.

| produzione | sorgente | eventi | pezzi | semi | CPU (stima) | disco |
|---|---|---|---|---|---|---|
| `lastra_muoni_1mm` | 100 anni di muoni di Hall A (angoli AGATA, `gun_muons_hallA.mac`) sul piano del WC da solo, 6.4057e-4 Hz | 2021500 | 203 da 10000 | base 40 | ~750 h | ~3.5 GB |
| `lastra_muoni_2mm` | idem, lastra da 2 mm | 2021500 | 203 da 10000 | base 41 | ~800 h | ~3.5 GB |
| `lastra_gamma_1mm` | 24 ore di gamma a righe di Hall A (`gun_gammas_background_righe.mac`, scatola del WC), 13832 Hz | 1.195e9 | 299 da 4e6 | base 42 | ~900 h | ~7 GB |
| `lastra_gamma_2mm` | idem, lastra da 2 mm | 1.195e9 | 299 da 4e6 | base 43 | ~1000 h | ~8 GB |

- **Geometria** `single_estremita` (il WC da solo, senza pannelli). Lastra: EJ-286 sul fondo,
  curva 15 mm, fettine da 4.5 mm con raggi di 10 mm, bordi a specchio, rivestimento Teflon.
- **Scintillazione della lastra a 1000 fotoni/MeV**, con l'origine di ogni fotone
  (`/wc/output/photonOrigin true`): in analisi si riscala a 0-1000. INDISPENSABILE, e' gia'
  nello script.
- **Muoni**: la macro `gun_muons_hallA.mac` (quella di AGATA), col piano spostato e
  rimpicciolito sul WC da solo (`MAC_DOPO`: centro 0 0 200 mm, 1920 x 1300 mm) e il suo rate
  (`RATE`). Il rate scritto nella macro (0.001379 Hz) e' per il piano grande di `single_pan3`:
  qui non vale, e lo script lo sa.
- **Tempi per pezzo** (misurati sul Mac): muoni ~1.3 s per muone generato (10000 = 3.6 ore),
  gamma ~2-4 ms per gamma (4e6 = 2.5-4.5 ore); con la lastra da 2 mm un po' di piu'. Dentro le
  12 ore del job con margine. **Totale ~3500 ore di CPU, ~22 GB.**

## Regole

- Non modificare macro, script o immagine. Non cambiare parametri.
- Gli script si lanciano con `bash`, sul nodo di login. **Non con `sbatch`**: calcolano i pezzi
  e sottomettono se stessi come job array.
- Niente commit o push sul repository: e' pubblico.
- Prima la prova (punto 2), e il risultato del controllo a Luigi, poi la produzione.

## 1. Il codice

Serve il codice del ramo `pannelli` con `single_estremita` e le modifiche a
`bouchet_produci.sh` (variabili `RATE`, `MAC_DOPO`, `MACRO_MUONI`). Nel clone del repository
(in `LEGGIMI.md` e' `~/Testbeam2026_WC`):

```bash
cd ~/Testbeam2026_WC && git fetch origin && git checkout pannelli && git merge --ff-only origin/pannelli
C=$(git rev-parse --short HEAD); echo $C      # il commit da usare, lo stesso che ha indicato Luigi
ls docker/bouchet_lastre.sh docker/bouchet_compila.sh docker/controlla_lastre.py
```

Poi l'immagine. Due strade:

**Strada A: immagine costruita dal commit** (`bash docker/costruisci.sh <utente_dockerhub>` da
un checkout pulito, serve Docker): se c'e', `SIF=~/wcsim/wcsim_$C.sif` e si salta al punto 2.
Controllo: `apptainer exec $SIF cat /opt/wcsim/GIT_COMMIT` deve dire `$C`, senza `-mod`.

**Strada B (senza Docker): compilare il commit dentro l'immagine `577dff2` che c'e' gia'.**
L'immagine da' Geant4 11.4.2, i dataset e il compilatore; il codice nuovo sta in una cartella
su Bouchet che si monta al posto di `/opt/wcsim`. In una sessione interattiva:

```bash
salloc --cpus-per-task=4 --mem=8G --time=1:00:00
cd ~/Testbeam2026_WC && SIF=~/wcsim/wcsim_577dff2.sif bash docker/bouchet_compila.sh $C
```

(il percorso dell'immagine e' quello che avete usato per l'anno di muoni AGATA). Lo script
copia il commit in `~/wcsim/codice_$C`, compila nel container, fa girare 2 muoni e alla fine
stampa la riga da esportare. **In ogni shell da cui si lanciano prova e produzione**:

```bash
export APPTAINER_BIND=$HOME/wcsim/codice_$C:/opt/wcsim
SIF=~/wcsim/wcsim_577dff2.sif
apptainer exec $SIF cat /opt/wcsim/GIT_COMMIT     # deve dire $C (compilato dentro wcsim_577dff2.sif)
```

`bouchet_produci.sh` passa l'ambiente ai job (`sbatch --export=ALL`), quindi anche
`APPTAINER_BIND`. In `produzione.txt` la riga `codice` riporta il commit compilato.

## 2. Prova: 2 pezzi piccoli per produzione (~10 minuti)

```bash
cd ~/Testbeam2026_WC
SIF=$SIF BASE_OUT=~/scratch/wcsim bash docker/bouchet_lastre.sh prova
```

Crea `~/scratch/wcsim/prova_lastra_{muoni,gamma}_{1,2}mm/`: 553 muoni (10 giorni) e 199181
gamma (14 s) per spessore, 2 pezzi ciascuno. Quando i `.ok` sono 8:

```bash
ls ~/scratch/wcsim/prova_lastra_*/*.ok | wc -l            # 8
grep -l "G4Exception" ~/scratch/wcsim/prova_lastra_*/pezzo_*.log | head   # solo avvisi (Analysis_W001): ok
python3 docker/controlla_lastre.py ~/scratch/wcsim/prova_lastra_*
```

Ogni pezzo della prova dovrebbe durare 5-10 minuti (il tempo e' in fondo a ogni riga di
`*.slurm.log`). `controlla_lastre.py` stampa, per ogni prova, i numeri della prova e quelli del
Mac (sul Mac, con questi stessi script: gamma 1 mm 13962 eventi e 96360 fotoni per 1e6, muoni 1 mm
146 fotoni per PMT, 2 mm 154). Accordo
atteso: entro ~20-30% per i muoni (sono ~90 nell'acqua), ~5% per i gamma. Zeri, un fattore 2,
o un tempo per pezzo molto diverso da quello del Mac (nei log, `pezzo_*.log`, o in
`*.slurm.log`): fermarsi e mandare a Luigi l'uscita di `controlla_lastre.py` e un log.

## 3. Produzione

Stessa shell (con `APPTAINER_BIND` se strada B):

```bash
cd ~/Testbeam2026_WC
SIF=$SIF BASE_OUT=~/scratch/wcsim bash docker/bouchet_lastre.sh produzione
```

Sottomette 4 job array (203 + 203 + 299 + 299 pezzi), al massimo 100 pezzi alla volta per
produzione (`MAXPAR=...` per cambiarlo). Se ne serve solo una parte: `... produzione muoni_1mm
gamma_1mm`. Partizione e tempo: righe `#SBATCH` di `bouchet_produci.sh` (default `day`, 12 ore,
2 GB); per cambiarli `SBATCH_EXTRA="--partition=... --time=..."`.

- Stato: `squeue --me`; pezzi finiti: `ls ~/scratch/wcsim/lastra_*/*.ok | wc -l` (alla fine 1004).
- Pezzi falliti o fuori tempo: rilanciare lo stesso comando, rifa' solo i pezzi senza `.ok`.
- Controllo a meta' strada: `python3 docker/controlla_lastre.py ~/scratch/wcsim/lastra_*`.

## 4. Unire e mandare

Per ciascuna delle 4 cartelle (come per i muoni AGATA, `LEGGIMI.md` punto 4):

```bash
for d in ~/scratch/wcsim/lastra_*; do python3 ~/Testbeam2026_WC/docker/unisci_pezzi.py $d; done
```

Scrive `lastra_<nome>_unito.root` in ogni cartella (~22 GB in tutto) e alla fine controlla
righe, generati e legame fotoni-eventi. Da mandare a Luigi i quattro `_unito.root` con i loro
`produzione.txt`. I pezzi originali restano dove sono finche' Luigi non conferma.
