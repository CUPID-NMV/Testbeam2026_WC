# Produzione su Bouchet: il setup del LNGS col WC a pila, tutte le sorgenti

Istruzioni per lanciare la produzione su Bouchet (SLURM, Apptainer). Sono scritte per chi la
esegue (Donatella e il suo assistente). Procedura delle produzioni precedenti (lastre, pila):
stessa immagine `577dff2`, codice compilato dentro con `bouchet_compila.sh`. In piu' c'e' un
passo solo, una volta: scaricare G4NDL, i dati dei neutroni di Geant4, che l'immagine non ha.

## Perche'

E' il MC del setup del LNGS come sarebbe col WC nuovo: il WC con la **lastra di EJ-286 da
1 mm letta a pila** (le due scelte del 17/12) **sopra i tre pannelli di Yale**, nella
posizione misurata. Per WC e pannelli insieme ci sono **tutte le sorgenti che conosciamo**,
con la stessa fisica, in modo da avere le distribuzioni di fondo e di muoni del setup completo.

- **Geometria** `single_estremita_pan3`. Lastra di EJ-286 da 1 mm sul fondo del WC, guida a
  pila (ventaglio su tutta l'altezza), specchio R 98% con un velo d'acqua, PMT H13543 18 x 18
  mm alle due estremita', Teflon. Scintillazione della lastra prodotta a 1000 fotoni/MeV, con
  l'origine di ogni fotone (in analisi si riscala). Pannelli **senza ottica**: energia e
  posizione per pannello; la luce dei pannelli si mette in analisi con la mappa.
- **Fisica**, uguale per tutte le sorgenti: elettromagnetica + extra, ottica del WC, e la
  **fisica adronica** QGSP_BIC_HP con i neutroni termici (`/wc/physics/neutroni true`): i
  neutroni vengono trasportati, catturati e la cattura emette la sua cascata di gamma. Per
  questa serve G4NDL (punto 1b).
- Per tutte le sorgenti tranne i gamma a righe ci sono anche le ntuple `Depositi` e `Catture`
  (`/wc/output/neutroni true`), che servono in analisi a separare nel tempo le catture
  ritardate.

## Parametri

Tutto e' fissato in `docker/bouchet_lngs_pila.sh`: non serve passare altro.

| produzione | sorgente | statistica | eventi | pezzi | semi | CPU (stima) | disco (pezzi / unito) |
|---|---|---|---|---|---|---|---|
| `lngs_pila_muoni` | muoni di Sala A, angoli AGATA (`gun_muons_hallA.mac`) | 100 anni | 4.35e6 | 88 | 60 | ~110 h | 4.8 / 2.8 GB |
| `lngs_pila_gamma` | gamma a righe di Sala A, U, Th, K e radon (`gun_gammas_background_righe_pannelli.mac`) | 24 ore | 1.78e9 | 179 | 61 | ~80 h | 56 / 12 GB |
| `lngs_pila_catture_calcestruzzo` | gamma di cattura nel calcestruzzo | 10 anni | 1.36e6 | 7 | 62 | ~1 h | 0.1 / 0.1 GB |
| `lngs_pila_catture_acciaio` | gamma di cattura nelle lamiere d'acciaio | 10 anni | 1.65e6 | 9 | 63 | ~2 h | 0.2 / 0.1 GB |
| `lngs_pila_catture_banco` | gamma di cattura nel banco d'alluminio | 10 anni | 22672 | 1 | 64 | < 1 h | - |
| `lngs_pila_neutroni_termici` | neutroni termici di Sala A | 10 anni | 6.27e6 | 7 | 65 | ~1 h | 2.0 / 0.2 GB |
| `lngs_pila_neutroni_epitermici` | neutroni epitermici | 10 anni | 1.07e7 | 11 | 66 | ~2 h | 4.2 / 0.4 GB |
| `lngs_pila_neutroni_veloci` | neutroni veloci | 10 anni | 4.99e6 | 5 | 67 | ~1.5 h | 2.0 / 0.4 GB |
| `lngs_pila_neutroni_muoni` | neutroni dei muoni nella roccia | 1000 anni | 4.24e5 | 9 | 68 | < 1 h | 0.1 / 0.05 GB |
| `lngs_pila_radon_beta` | elettroni del 214Bi sulle superfici di WC e pannelli | 4e6 | 4e6 | 4 | 69 | < 1 h | 0.06 / 0.04 GB |
| `lngs_pila_pmt_k40` | gamma del 40K dei PMT | 1e7 | 1e7 | 10 | 70 | ~9 h | 1.6 / 1.1 GB |
| `lngs_pila_pmt_th232` | gamma della catena del 232Th dei PMT | 1e7 | 1e7 | 10 | 71 | ~7 h | 1.2 / 0.8 GB |
| `lngs_pila_pmt_u238` | gamma della catena del 238U dei PMT | 1e7 | 1e7 | 10 | 72 | ~6 h | 1.2 / 0.8 GB |

- **Totale ~220 ore di CPU (al piu' ~300), 350 pezzi, ~74 GB di pezzi e ~18 GB di file uniti.**
  Stime dalla prova sul Mac del 17/12 con gli stessi script. Ogni job chiede 1 core, 2 GB di
  memoria (ne usa ~0.4) e 12 ore. Il pezzo piu' lungo e' quello dei muoni: ~1-1.5 ore.
- Le produzioni sono indipendenti: si possono lanciare tutte insieme o a gruppi, coi nomi.

## Regole

- Non modificare macro, script o immagine. Non cambiare parametri.
- Gli script si lanciano con `bash`, sul nodo di login. **Non con `sbatch`.**
- Niente commit o push sul repository: e' pubblico.
- Prima la prova (punto 2), e il risultato del controllo a Luigi; poi la produzione.
- Le produzioni gia' fatte (`lastra_*`, `lastra_pila_*`) non si toccano. La produzione delle
  catture col WC da solo preparata il 16/12 (`lastra_catture_*`, `lastra_pila_catture_*`) e'
  annullata: non va lanciata. Questa la sostituisce.

## 1. Il codice (il commit indicato da Luigi)

```bash
cd ~/Testbeam2026_WC && git fetch origin && git checkout pannelli && git merge --ff-only origin/pannelli
C=$(git rev-parse --short HEAD); echo $C      # deve essere il commit indicato da Luigi
```

Compilare il commit dentro l'immagine `577dff2`, in una sessione interattiva:

```bash
salloc --cpus-per-task=4 --mem=8G --time=1:00:00
cd ~/Testbeam2026_WC && SIF=~/wcsim/wcsim_577dff2.sif bash docker/bouchet_compila.sh $C
exit
```

## 1b. G4NDL (una volta sola)

Sul nodo di login (scarica ~1.1 GB da cern.ch, 5-15 minuti; li mette in `~/wcsim/g4data`):

```bash
cd ~/Testbeam2026_WC && SIF=~/wcsim/wcsim_577dff2.sif bash docker/bouchet_g4ndl.sh
```

Lo script controlla l'MD5, scompatta, prova il montaggio e **alla fine stampa una riga
`export APPTAINER_BIND=...`**: va copiata, serve al punto successivo. Se il nodo di login non
puo' scaricare da cern.ch, fermarsi e dirlo a Luigi.

## 1c. In ogni shell da cui si lanciano prova e produzione

```bash
C=<il commit>
export APPTAINER_BIND=$HOME/wcsim/codice_$C:/opt/wcsim
export APPTAINER_BIND="$APPTAINER_BIND,..."     # la riga stampata alla fine da bouchet_g4ndl.sh, tale e quale
SIF=~/wcsim/wcsim_577dff2.sif
apptainer exec $SIF cat /opt/wcsim/GIT_COMMIT     # deve dire $C
```

L'ordine conta: prima il codice, poi G4NDL. `bouchet_lngs_pila.sh` controlla
da solo che il codice sia quello giusto e che G4NDL sia montato; se manca qualcosa si ferma
e dice cosa.

## 2. Prova: 2 pezzi piccoli per produzione (~20-40 minuti)

```bash
cd ~/Testbeam2026_WC
SIF=$SIF BASE_OUT=~/scratch/wcsim bash docker/bouchet_lngs_pila.sh prova
```

Crea le 13 cartelle `~/scratch/wcsim/prova_lngs_pila_*/`, con 2 pezzi ciascuna (26 job,
~1.5 ore di CPU in tutto). Quando i `.ok` sono 26:

```bash
ls ~/scratch/wcsim/prova_lngs_pila_*/*.ok | wc -l                                   # 26
grep -l "G4Exception" ~/scratch/wcsim/prova_lngs_pila_*/pezzo_*.log | head           # vedi sotto
python3 docker/controlla_lngs_pila.py ~/scratch/wcsim/prova_lngs_pila_*
```

- Negli avvisi di Geant4 sono normali `Analysis_W001` (in tutti i log), qualche traccia
  incastrata (`GeomNav1002`) e qualche avviso dell'ottica (`G4OpBoundaryProcess`). Un errore
  vero ferma il pezzo, che resta senza `.ok`.
- `controlla_lngs_pila.py` stampa per ogni produzione, per 1e6 eventi generati: eventi scritti,
  eventi con fotoni ai PMT, fotoni ai PMT, eventi con un pannello sopra 1.75 MeV, catture di
  neutroni; per i muoni anche i fotoni per PMT per muone nell'acqua (~190). Accanto mette gli
  stessi numeri della prova sul Mac (stessi script, stesso codice) e la differenza in sigma.
  **Atteso: entro ~3 sigma.** Stampa anche il tempo per evento e la durata prevista di un
  pezzo della produzione.
- Da fermarsi e mandare a Luigi l'uscita di `controlla_lngs_pila.py` e un log se: zeri,
  differenze oltre ~4 sigma o di un fattore 2, un pezzo previsto oltre 8 ore.

## 3. Produzione

Stessa shell (con `APPTAINER_BIND`):

```bash
cd ~/Testbeam2026_WC
SIF=$SIF BASE_OUT=~/scratch/wcsim bash docker/bouchet_lngs_pila.sh produzione
```

Sottomette 13 job array (350 pezzi), al massimo 100 pezzi alla volta per produzione.

- Stato: `squeue --me`; pezzi finiti: `ls ~/scratch/wcsim/lngs_pila_*/*.ok | wc -l` (alla
  fine 350).
- Pezzi falliti o fuori tempo: rilanciare lo stesso comando, rifa' solo i pezzi senza `.ok`
  (per una produzione sola: `... produzione <nome>`, es. `produzione muoni`).
- Controllo a meta' strada: `python3 docker/controlla_lngs_pila.py ~/scratch/wcsim/lngs_pila_*`.

## 4. Unire e mandare

Unione con due filtri, che tolgono solo cio' che non arriva mai a un trigger (i gamma a
righe scriverebbero ~56 GB; uniti e filtrati ~12 GB):
- gamma a righe: `--filtro-pannelli 0.3`, tiene gli eventi con fotoni ai PMT o con piu' di 0.3
  MeV in un pannello (le soglie dei SiPM sono a ~1.8 MeV);
- tutte le altre: `--emin-depositi-kev 1`, toglie dalla ntupla `Depositi` i depositi sotto
  1 keV (urti dei neutroni termici).

In una sessione interattiva (i gamma vogliono qualche GB di memoria e ~1 ora):

```bash
salloc --cpus-per-task=1 --mem=16G --time=4:00:00
cd ~/scratch/wcsim
python3 ~/Testbeam2026_WC/docker/unisci_pezzi.py --filtro-pannelli 0.3 lngs_pila_gamma
for d in lngs_pila_*; do
  [ "$d" = lngs_pila_gamma ] && continue
  python3 ~/Testbeam2026_WC/docker/unisci_pezzi.py --emin-depositi-kev 1 $d
done
```

Ogni produzione da' `lngs_pila_<nome>/lngs_pila_<nome>_unito.root` (13 file, ~18 GB), e il
filtro usato e' scritto nel file. Alla fine di ognuna `unisci_pezzi.py` stampa
`controlli OK`. Da mandare a Luigi i 13 `_unito.root` con i loro `produzione.txt` (sul
cloud, in `nmv-data/WC/MC_LNGS/`, come le altre). **I pezzi originali restano dove sono
finche' Luigi non conferma.**
