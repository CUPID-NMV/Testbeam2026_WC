# Correzione del piedistallo per cella del DRS4 (metodo PADME) sui dati del LNGS

Per chi analizza i file grezzi del LNGS (pannelli e WC, V1742 a 750 MS/s) su una macchina
propria. Basta `padme_drs4.py`, in questa cartella: non dipende da nient'altro del
repository, ne' da tabelle gia' fatte. La tabella si calcola dal file della run stessa.

## Cosa fa

Il V1742 (chip DRS4) ha 1024 celle per canale, in un buffer circolare. Il piedistallo di
ogni campione dipende dalla cella che l'ha registrato: per il campione t la cella e'
`(t + SIC) mod 1024`. SIC e' la cella d'inizio dell'evento, nel file in
`/events/start_index_cell`: 4 colonne, una per gruppo di 8 canali, quindi i canali 16-23
usano la colonna 2. Rif.: Georgiev et al., J. Phys. Conf. Ser. 2255 (2022) 012008 (PADME).

Per ogni run e per ogni canale:
1. **Tabella per cella.** Nei primi 20000 eventi si toglie a ogni traccia la sua mediana. Si
   tengono i campioni entro ±10 conteggi da quella mediana (±15 per i PMT), cosi' gli
   impulsi restano fuori. Poi si fa la media per cella. Le ultime 20 celle della traccia non
   si usano.
2. **Correzione.** A ogni campione si toglie il valore della tabella per la sua cella. Va
   fatta **subito dopo la lettura, prima di tutto il resto**: base, carica, ampiezza.

E' lo stesso metodo dell'analisi del LNGS a Frascati (cariche "v2"). Su una run di prova lo
script da' la stessa tabella, a meno di 1e-6 conteggi.

## Cosa serve

- python3 con numpy e h5py;
- i file `.h5.gz` della run (quelli di `nmv-data/WC/LNGS/`);
- memoria: ~3-4 GB per un file da 100000 eventi.

## Uso

Da riga di comando, per vedere la tabella e il controllo prima/dopo (~15 s a run):

```bash
python3 padme_drs4.py LNGS__54-0V_0021_750Ms_55PT.h5.gz --controllo
python3 padme_drs4.py RUN.h5.gz --canali 16 17 18 --salva tabella_RUN.npz
```

Dentro un'analisi:

```python
import padme_drs4 as P
tracce, sic, info = P.leggi_h5("RUN.h5.gz")     # tracce[c]: (eventi, campioni) int16; sic[c]: (eventi,)
tab = P.tabelle(tracce, sic)                    # tab[c]: (1024,), in conteggi ADC
y16 = P.correggi(tracce[16], sic[16], tab[16])  # float32, stessa forma di tracce[16]
# da qui l'analisi di sempre su y16 (base, ampiezza, carica)
# facoltativo, la base come a Frascati: y16 = P.base_evento(y16, info["dt_ns"], 10)
```

**Run con pochi eventi.** Sotto ~2000 eventi lo script avvisa che alcune celle hanno meno
di 100 campioni. In quel caso si usa la tabella di una run grande vicina: la tabella e'
stabile fra le run, a 0.06 conteggi.

```bash
python3 padme_drs4.py RUN_GRANDE.h5.gz --salva tabella_grande.npz
python3 padme_drs4.py RUN_PICCOLA.h5.gz --tabella tabella_grande.npz --controllo
```

Dentro un'analisi la tabella salvata si carica con `P.carica_tabelle("tabella_grande.npz")`.

## Controllo atteso

`--controllo` prende gli eventi senza impulso nel canale e ne calcola la carica, nel
cancello 250-1330 ns per i SiPM e 241-361 ns per i PMT. Poi stampa quanto il picco di quella
carica cambia con la SIC (rms su bin di 16 celle) e la larghezza del piedistallo, prima e dopo
la correzione. Run 0021 (54 V):

| canale | picco contro SIC, prima -> dopo (ADC·ns) | larghezza del piedistallo, prima -> dopo (ADC·ns) |
|---|---|---|
| ch16 (SiPM) | 1153 -> 371 | 4590 -> 4418 |
| ch17 (SiPM) | 1356 -> 549 | 5172 -> 5010 |
| ch18 (SiPM) | 1079 -> 371 | 4673 -> 4549 |
| ch20 (PMT) | 116 -> 4 | 142 -> 82 |
| ch21 (PMT) | 131 -> 7 | 227 -> 195 |

Su un'altra run (`LNGS___54-0V_0001`) i numeri sono gli stessi entro ~10%.

## Quanto conta per i pannelli

Un p.e. del SiPM vale ~11 conteggi di ampiezza e ~2000 ADC·ns di carica (11 x 181).

- **Ampiezze dei SiPM:** quasi niente. La mediana negli eventi vuoti cambia con la SIC di
  0.6 conteggi prima e dopo, cioe' ~0.05 p.e.
- **Cariche dei SiPM:** la dipendenza dalla SIC scende di ~3 volte, da 0.55-0.68 a 0.18-0.27
  p.e. rms. **Non sparisce del tutto**, e la causa del residuo non e' stata studiata. La
  larghezza del piedistallo resta ~2.2-2.5 p.e., dominata dai conteggi di buio (~1.4 MHz su
  ~1.1 µs di cancello).
- **Alle soglie dei pannelli** (centinaia di p.e.) l'effetto e' trascurabile. Conta per gli
  studi a pochi p.e.: buio, crosstalk, scan delle soglie.
- **Sui PMT del WC** la correzione e' importante: il piedistallo diventa piatto contro la SIC
  e si stringe.
