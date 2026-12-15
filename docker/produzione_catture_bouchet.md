# Produzione su Bouchet: gamma di cattura di neutroni nel WC con le lastre, 10 anni per sorgente

Istruzioni per lanciare la produzione su Bouchet (SLURM, Apptainer). Sono scritte per chi la
esegue (Donatella e il suo assistente). E' la stessa procedura della produzione delle lastre
(`docker/produzione_lastre_bouchet.md`) e della pila (`docker/produzione_pila_bouchet.md`):
stessi script, stessa immagine; cambiano i nomi delle produzioni, la sorgente e il commit.

## Perche'

Oltre ai gamma delle righe di Hall A (fino a 2.6 MeV) nel fondo del LNGS ci sono i gamma della
cattura di neutroni termici nelle pareti e nelle strutture, fino a ~8 MeV. Sono pochi
(~0.025 Hz sulla scatola del WC) ma depositano tanta energia, quindi passano anche soglie che
tolgono quasi tutte le righe. Finora per le lastre c'erano solo 94 giorni, e solo per la
caramella da 1 mm. Questa produzione da' **10 anni per sorgente** ai tre readout gia' prodotti
su Bouchet: caramella 1 mm, caramella 2 mm e pila 1 mm.

Il MC non ha la fisica adronica: i neutroni non si simulano. Si simulano i gamma che la cattura
emette, uno per evento, con l'energia estratta dalle righe (non la cascata intera di una
cattura).

## Parametri

Tutto e' fissato in `docker/bouchet_lastre.sh`: non serve passare altro.

| produzione | sorgente | readout | semi | CPU (stima) |
|---|---|---|---|---|
| `lastra_catture_fe_1mm` | Fe | caramella 1 mm | base 46 | ~175 h |
| `lastra_catture_si_1mm` | Si | caramella 1 mm | base 47 | ~100 h |
| `lastra_catture_fe_2mm` | Fe | caramella 2 mm | base 48 | ≤ 150 h |
| `lastra_catture_si_2mm` | Si | caramella 2 mm | base 49 | ≤ 85 h |
| `lastra_pila_catture_fe_1mm` | Fe | pila 1 mm | base 50 | ≤ 140 h |
| `lastra_pila_catture_si_1mm` | Si | pila 1 mm | base 51 | ≤ 75 h |

- **Sorgenti**: ferro (56Fe(n,γ), le due righe principali a 7.63 e 7.65 MeV) e silicio
  (28Si(n,γ), righe ENSDF) delle pareti, macro `gun_gammas_cattura_pareti_fe_wc.mac` e
  `gun_gammas_cattura_pareti_si_wc.mac`: flusso isotropo dalla scatola dei gamma del WC
  (1300 x 1300 x 300 mm, 49400 cm², la stessa di `gun_gammas_background_righe.mac`).
- **Statistica**: rate 0.0247 Hz per sorgente, cioe' l'intero flusso di cattura dal fit
  dell'eccesso dei pannelli al LNGS. Per ogni produzione **10 anni = 7794727 gamma, 78 pezzi
  da 100000**.
- **Readout**: le stesse righe di macro delle produzioni `lastra_*` (caramella, commit
  f3dc099) e `lastra_pila_*` (pila, commit 72bb53a), con la scintillazione della lastra
  prodotta a 1000 fotoni/MeV e l'origine dei fotoni. Il codice della simulazione non e'
  cambiato dal 72bb53a: cambiano solo gli script.
- **Tempi** (stima): caramella 1 mm ~80 ms per gamma col Fe e ~46 ms col Si, cioe' pezzi da
  1e5 di ~2.2 e ~1.3 ore. Base: la notte del 4-5/12 sul Mac (Fe 113 ms, Si 65 ms) divisa per
  1.4, il rapporto Mac/Bouchet dei gamma a righe. Il 2 mm e la pila sono un po' piu' veloci:
  per eccesso 0.85 e 0.77 volte la caramella 1 mm, come nella prova sul Mac (con muoni e gamma
  a righe il 2 mm era 1.8 volte piu' veloce, la pila 2.6). Pezzi dentro le 12 ore del job con
  largo margine. **Totale ~550-720 ore di CPU, ~4.5 GB di pezzi (piu' altrettanto per i file
  uniti).**

## Regole

- Non modificare macro, script o immagine. Non cambiare parametri.
- Gli script si lanciano con `bash`, sul nodo di login. **Non con `sbatch`.**
- Niente commit o push sul repository: e' pubblico.
- Prima la prova (punto 2), e il risultato del controllo a Luigi, poi la produzione.
- Le produzioni gia' fatte (`lastra_muoni_*`, `lastra_gamma_*`, `lastra_pila_*`) non si
  toccano.

## 1. Il codice (il commit indicato da Luigi)

```bash
cd ~/Testbeam2026_WC && git fetch origin && git checkout pannelli && git merge --ff-only origin/pannelli
C=$(git rev-parse --short HEAD); echo $C      # deve essere il commit indicato da Luigi
```

Poi, come per le lastre e la pila (compilare il commit dentro l'immagine `577dff2`), in una
sessione interattiva:

```bash
salloc --cpus-per-task=4 --mem=8G --time=1:00:00
cd ~/Testbeam2026_WC && SIF=~/wcsim/wcsim_577dff2.sif bash docker/bouchet_compila.sh $C
```

(Il codice della simulazione e' quello del 72bb53a, la pila: se `~/wcsim/codice_72bb53a` c'e'
gia', si puo' usare quello al posto di una compilazione nuova, con `C=72bb53a` qui sotto. Gli
script nuovi arrivano comunque col `git merge` del punto 1, perche' si lanciano dal repository.)

E **in ogni shell da cui si lanciano prova e produzione**:

```bash
export APPTAINER_BIND=$HOME/wcsim/codice_$C:/opt/wcsim
SIF=~/wcsim/wcsim_577dff2.sif
apptainer exec $SIF cat /opt/wcsim/GIT_COMMIT     # deve dire $C
```

## 2. Prova: 2 pezzi piccoli per produzione (~15-30 minuti)

```bash
cd ~/Testbeam2026_WC
SIF=$SIF BASE_OUT=~/scratch/wcsim bash docker/bouchet_lastre.sh prova \
    catture_fe_1mm catture_si_1mm catture_fe_2mm catture_si_2mm pila_catture_fe_1mm pila_catture_si_1mm
```

Crea `~/scratch/wcsim/prova_lastra_*catture_*/`: 21341 gamma (10 giorni) per produzione, 2
pezzi ciascuna. Quando i `.ok` sono 12:

```bash
ls ~/scratch/wcsim/prova_lastra_*catture_*/*.ok | wc -l           # 12
grep -l "G4Exception" ~/scratch/wcsim/prova_lastra_*catture_*/pezzo_*.log | head   # solo avvisi (Analysis_W001): ok
python3 docker/controlla_lastre.py ~/scratch/wcsim/prova_lastra_*catture_*
```

`controlla_lastre.py` stampa per ogni produzione gli eventi con fotoni ai PMT e i fotoni per
1e6 gamma, accanto ai numeri del Mac: la stessa prova, con gli stessi script e lo stesso codice
(16/12, `Analysis_lastra/mc_catture_bouchet_rif`). Accordo atteso: entro ~10% sugli eventi e
sui fotoni (le due prove hanno ±3% e ±3-4% di statistica). Zeri, un fattore 2, o un
tempo per pezzo molto diverso da quello della tabella: fermarsi e mandare a Luigi l'uscita di
`controlla_lastre.py` e un log.

## 3. Produzione

Stessa shell (con `APPTAINER_BIND`):

```bash
cd ~/Testbeam2026_WC
SIF=$SIF BASE_OUT=~/scratch/wcsim bash docker/bouchet_lastre.sh produzione \
    catture_fe_1mm catture_si_1mm catture_fe_2mm catture_si_2mm pila_catture_fe_1mm pila_catture_si_1mm
```

Sottomette 6 job array da 78 pezzi, al massimo 100 pezzi alla volta per produzione.

- Stato: `squeue --me`; pezzi finiti: `ls ~/scratch/wcsim/lastra_*catture_*/*.ok | wc -l`
  (alla fine 468).
- Pezzi falliti o fuori tempo: rilanciare lo stesso comando, rifa' solo i pezzi senza `.ok`.
- Controllo a meta' strada: `python3 docker/controlla_lastre.py ~/scratch/wcsim/lastra_*catture_*`.

## 4. Unire e mandare

```bash
for d in ~/scratch/wcsim/lastra_*catture_*; do python3 ~/Testbeam2026_WC/docker/unisci_pezzi.py $d; done
```

Scrive `lastra_catture_{fe,si}_{1,2}mm_unito.root` e `lastra_pila_catture_{fe,si}_1mm_unito.root`.
Da mandare a Luigi i sei `_unito.root` con i loro `produzione.txt` (sul cloud, in
`nmv-data/WC/MC_LNGS/`, come le altre). I pezzi originali restano dove sono finche' Luigi non
conferma.
