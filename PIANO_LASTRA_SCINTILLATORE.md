# Lastra di scintillatore nel WC: idea, piano del MC e decisioni aperte

## Punto della situazione (4 dicembre, sera)

**Obiettivi (utente):**
1. più fotoni Cherenkov ai PMT;
2. togliere il più possibile la scintillazione dai gamma.

**Punti fermi:** finestra del PMT da 8 mm; fodera di Teflon.

**Riferimento:** elettrone del testbeam al centro, 10 cm d'acqua, 4719 Cherenkov fra 300 e 700 nm. Disegno attuale nel MC
(Teflon): 65 fotoni ai due PMT, 8.75 PE per PMT. "Ideale" = MC o stima senza perdite reali. "Realistico" = ×0.4-0.5
(fattore MC/dati delle fibre) o 50-70% di rendimento per le rastremature. Scintillazione dai gamma rispetto alle fibre di
oggi (26 cm³ di polistirene a ~3000 fotoni/MeV). Il Cherenkov degli elettroni Compton nell'acqua resta in tutti i casi.

| opzione | PE per PMT ideale | PE per PMT realistico | scintillazione dai gamma |
|---|---|---|---|
| 0: fibre attuali (37, a metà profondità) | 8.75 (MC) | ~3-4 | 1 |
| 0a: come 0, con fibre non scintillanti | 8.75 | ~3-4 | ~0.04 (MC: fondo della coincidenza ×25 più basso) |
| 0b: PMT H10721-210 (QE ~0.40 nel blu) | ×1.3 su qualunque opzione | | |
| 0c: più fibre, due strati (tipo WBC3) | ~13 (MC ×1.52) | ~5-6 | ~1.2 |
| A3b: lastra di acrilico WLS sul fondo + fibre verdi nelle scanalature | ~6-9 | ~3-4 | 1 (le fibre restano; 0.04 se non scintillanti) |
| A1/A2: lastra scintillante sul fondo (5 mm) | Cherenkov come A3b, più decine di PE di scintillazione | | **~100-200**: solo con la separazione per forma; contro l'obiettivo 2 |
| E: lastre di acrilico WLS sulle pareti corte + fibre verdi corte | ~1.3 (due passaggi WLS) | <1 | ~0.2 |
| **E2: lastre di acrilico WLS sulle pareti corte, rastremate sulla finestra da 8 mm, senza fibre** | **~14 / 8 / 3** (1 / 2 / 5 mm) | **~7-10 / 4-6 / ~2** | **~0** |

Le stime di E2 sono grezze e ottimistiche:
- la tanica è trattata come sfera integratrice con R = 0.95;
- 50% del Cherenkov sotto 400 nm, WLS 0.9, intrappolamento in acqua 0.45, 60% della luce al bordo superiore;
- rastrematura ideale; QE ~0.31 a ~425 nm.

**Disegno del MC proposto (4 dicembre):**
- **Fase 0, senza toccare il codice:**
  - C0 col Teflon e fibre non scintillanti (`/wc/fiber/scintYield 0`); QE dell'H10721 applicata in analisi;
  - **solo muoni di Hall A (angoli AGATA) e gamma a righe**. Gli elettroni del testbeam non servono: l'aggancio ai dati
    esiste già (ε = 0.143, catena ottica), e i dati del testbeam sono con l'alluminato, non col Teflon.
  - **Lanciata il 4 dicembre alle 17:35** (`Analysis_lastra/generatori/mc_fase0.sh`, uscita in `Analysis_lastra/mc_fase0/`):
    `single`, Teflon, raccordo vero (tubo di PMMA), fibre a 7000 fotoni/MeV con l'etichetta d'origine (si riscala a ~3000
    o a 0 in analisi), catena ottica per evento. Muoni: piano rifatto per il WC da solo (z = 200 mm, 1920 × 1300 mm,
    55.4 muoni generati al giorno), 2·10⁴ generati, ~15% nella tanica. Gamma: 10⁶ a righe = **72 s di Hall A** (13832 Hz).
  - **Rilanciata il 4 dicembre alle ~18:40 con la geometria giusta** (utente: il raccordo "e' uguale a quello del MC del
    testbeam [...] WC non e' piu' cambiato dal testbeam"): `single` di serie, `/wc/ottica/raccordo false`, PMT a filo
    del coperchio; binario `build-arm64-lastra` (lo stesso delle prove E2); etichetta `f0c`. La prima (raccordo da 10 cm
    sopra il coperchio, PMT a z ≈ 151 mm) e' in `mc_fase0/col_raccordo_10cm/` (i muoni interrotti).
  - Tempi misurati: 0.33 s per muone generato (~2 s per muone nella tanica), ~0.6 ms per gamma.
  - **Risultati della fase 0 `f0c` (fibre, PMT sul coperchio, Teflon, H10721; MC ideale: senza scala della luce
    dell'acqua, senza buio, PE = fotoni × QE).** 2·10⁴ muoni generati = 361 giorni, 3222 nell'acqua (8.9 al giorno);
    10⁶ gamma = 72.3 s di Hall A.

    | fibre | PE/PMT | A∪B ≥ 1 | A∩B ≥ 1 | A∩B ≥ 2 | gamma A∪B ≥ 1 | gamma A∩B ≥ 1 | gamma A∩B ≥ 2 | gamma A∩B ≥ 3 |
    |---|---|---|---|---|---|---|---|---|
    | scintillanti (3000 fotoni/MeV) | 9.67 | 98.3% | 94.5% | 89.7% | 43.6 Hz | 5.6 Hz | 0.73 Hz (53 ev.) | 0.42 Hz (30) |
    | non scintillanti | 9.33 | 98.3% | 94.5% | 89.7% | 41.9 Hz | 4.5 Hz | 0.12 Hz (9) | < 0.04 Hz (0) |

    Tempo vero dei muoni: ~0.88 s per muone generato (4200-4450 s per 5000), non 0.33 come nella prova.
  - Gamma della prima fase 0, COL RACCORDO SBAGLIATO (10⁶, 72.3 s di Hall A, QE dell'H10721, MC senza scala della luce
    dell'acqua e senza buio; da rifare con `f0c`):
    A∩B ≥ 2 PE 0.51 Hz con le fibre a 3000 fotoni/MeV, 0.04 Hz (3 eventi) con le fibre non scintillanti; A∩B ≥ 1 PE
    4.1 / 3.2 Hz.
  - **Da decidere:** 10⁶ gamma danno ~30-40 eventi di fondo nell'AND (~17% d'errore). Un'ora di Hall A (5·10⁷ gamma) sono
    ~8 ore di CPU, ~1 ora su 8 core: non lanciata senza l'ok.
- **Fase 1: decisa dall'utente il 4 dicembre** ("io farei oltre la fase 0 solo la fase 1 con opzione E2 ovviamente con il
  nuovo PMT e il teflon. La geometria resta esattamente la stessa quindi i PMT restano dove sono [...] spessore piastre 1
  2 3 e 5"). **Solo E2**; le altre opzioni (A1/A2/A3b, E) non si simulano.
  - Fatta la geometria `single_estremita` (CLAUDE.md, `src/SingleModuleDetectorEstremita.cc`, comandi `/wc/lastra/`),
    PMT a X = ±440 mm come oggi: la rastrematura piega di ~4 cm verso l'interno.
  - **Prove brevi del 4 dicembre (600 muoni di Hall A per spessore, ~100 nell'acqua; `Analysis_lastra/mc_fase1/`, QE
    dell'H10721): ~0.8-1.1 PE per PMT con 1, 2, 3, 5 mm, contro ~6.7 delle fibre nello stesso MC (fase 0, prova da 31
    muoni).** Quasi niente dipendenza dallo spessore e dall'altezza della rastrematura (20, 50, 90 mm).
  - Catena ottica (per 100 Cherenkov): le lastre assorbono nel WLS 10-12 fotoni (le fibre 18); dei riemessi arriva al
    PMT lo 0.3-0.8% (con le fibre il 6%); ~90% dei riemessi torna nell'acqua. Circa metà dei PE viene dal Cherenkov
    visibile (> 410 nm, non assorbito dal bis-MSB) che la lastra porta su come guida di luce.
  - Le stime di E2 qui sopra erano ottimistiche in due punti: la cattura (29% supposto, 10-12% nel MC: la fodera e
    l'acqua assorbono prima) e la rastrematura (6-30% supposto, nel MC una rastrematura semplice immersa nell'acqua perde
    quasi tutto: riflessione totale solo oltre 63°, e da 358 mm a 8 mm in 5-9 cm non e' adiabatica).
  - **Correzione (utente, 4/12 sera): il PMT ha la finestra a filo della parete esterna del coperchio**, come nella
    `single` (z = 59.5 mm), non 10 cm sopra come col raccordo del MC. Corretto in `single_estremita` (bacchetta di 8.9 mm
    nel coperchio). Prove rifatte (`*_prova2_*`): **1.0-1.1 PE per PMT** con 1/2/3/5 mm (A∩B ≥ 1 PE 13-28%), riemessi al
    PMT 0.6%. La fase 0 era stata lanciata col raccordo (PMT a z ≈ 151 mm): da rifare col PMT sul coperchio
    (prova in `mc_fase0/muoni_coperchio_prova`). Da chiarire dove sta davvero il tubo di PMMA da 10 cm del 25/11.
  - Riferimento alla pari (fibre col PMT sul coperchio, 600 muoni, `mc_fase0/muoni_coperchio_prova`): **9.4 PE per PMT**
    con le fibre non scintillanti (9.7 a 3000 fotoni/MeV), A∩B ≥ 1 PE 92%.
  - **Lastra centrata sull'asse del foro, rastrematura dritta** (utente, 4/12 sera: "non facciamogli fare la curva [...]
    allinea la parte rettangolare al centro del foro"; `/wc/lastra/posizione foro`, ora di serie; prove `*_foro_prova3_*`):
    **1.1-1.3 PE per PMT** con 1/2/3/5 mm (A∩B ≥ 1 PE 23-30%), riemessi al PMT 0.7-0.8%. Togliere la curva guadagna
    ~20%: il collo di bottiglia e' la convergenza da 358 a 8 mm, non la piega.
  - **Specchio su bordi e rastrematura** (utente, 4/12 sera: "mettiamo il riflettente su bordi e rastrematura";
    `/wc/lastra/riflettente true`, R 0.90 con velo d'aria; prove `*_foro_rifl_prova4_*`): **1.24 / 1.51 / 1.83 / 1.61 PE
    per PMT** con 1/2/3/5 mm (±10% statistico). I riemessi che arrivano al PMT raddoppiano (0.7-0.8% -> 1.4-1.5%), ma la
    rastrematura a specchio non raccoglie piu' l'UV ne' il Cherenkov visibile dall'acqua (cattura 12 -> 9-11%, Cherenkov
    diretto al PMT 0.11 -> 0.02-0.05%). Contro 9.4 delle fibre: ancora 5-8 volte meno.
- **Fase 1, come era stata proposta** (prima della decisione): geometria `single_estremita`:
  - lastre di acrilico WLS sulle pareti corte, spessore 1 / 2 / 5 mm, con la rastrematura su un cilindro da 8 mm;
  - materiale di acrilico con un nome suo (non `G4_PLEXIGLASS`, usato dal cladding e dal tubo);
  - spettri del bis-MSB, e lunghezza d'assorbimento al picco da macro;
  - con i muoni e i gamma, **più gli elettroni del testbeam in poche X per l'uniformità lungo X** della lettura alle
    estremità.
- **Fase 2:** varianti sul fondo (A3b, ed eventualmente A1/A2).
- **Da decidere:** PMT a X = ±440 mm come oggi (rastrematura piegata di ~4 cm) o sopra le lastre (X ≈ ±475 mm); spessori.

**Conclusione:** E2 è l'unica opzione che può migliorare entrambi gli obiettivi. 0a (fibre non scintillanti) è il
miglioramento più semplice per l'obiettivo 2 col disegno attuale. Le lastre scintillanti (A1/A2) vanno contro
l'obiettivo 2.

Iniziato il 2026-12-04, nella sessione sull'efficienza del testbeam. L'utente ha chiesto di tenere nota di tutte le opzioni
proposte: **risponderà alla fine**. Finché non risponde, nel codice del MC non si tocca niente: sono modifiche sostanziali e
vanno fatte solo col suo ok esplicito.

## L'idea (utente)

Mettere nella tanica, sempre piena d'acqua, un piano di scintillatore che copre tutta la tanica (~98 × 38 cm²). Un muone
darebbe così due segnali, il Cherenkov nell'acqua e la scintillazione nella lastra, e la loro combinazione potrebbe aiutare a
riconoscere i gamma.

**Prototipo da usare:** quello del LNGS, lo stesso della BTF. Il readout resta quello di adesso: due PMT sul coperchio
alle estremità, finestra da 8 mm, fasci da 37 fibre da 1 mm dentro i tubi di PMMA.

## Cosa è stato detto nella discussione (4 dicembre)

- **Luce:** un muone produce ~3300 fotoni Cherenkov in 10 cm d'acqua; in una plastica tipo EJ-200 produce ~4000 fotoni
  con 2 mm e ~13000 con 5 mm.
- **Forma del segnale:** con uno scintillatore veloce Cherenkov e scintillazione arrivano insieme in un solo impulso.
  Con uno lento (tipo EJ-240, ~285 ns) si vedono separati: un picco pronto (Q_pronta, il Cherenkov) e una coda lunga
  (Q_coda, la scintillazione). Al testbeam gli impulsi del fascio di fibre mostrano già il 40% della carica in coda,
  contro l'11-13% del Cherenkov.
- **Gamma:** in una lastra sottile l'ampiezza da sola non separa i muoni dai gamma. Un muone deposita ~0.4 MeV in 2 mm e
  ~1.3 MeV in 5 mm; un elettrone Compton da un gamma da 2.6 MeV arriva a 2.4 MeV. Per separarli in ampiezza servirebbero
  ~1.5 cm di plastica (gamma del torio) o ~4 cm (gamma di cattura). Il guadagno viene solo dal chiedere i due segnali
  insieme, o dal taglio nel piano (Q_pronta, Q_coda). La sola lastra avrebbe decine di Hz di falsi, contro gli ~0.5 Hz
  del WC.
- **Neutroni:** la lastra rallenta i neutroni quasi come l'acqua (potere rallentante 0.79 volte quello dell'acqua per
  cm). Se prende il posto dell'acqua, la capacità di rallentare dello strato cambia di −0.4% con 2 mm e −1% con 5 mm.
- **Readout con finestra da 8 mm:** una guida di luce non può concentrare la luce di una lastra grande su un fotocatodo
  piccolo (étendue). Serve uno spostatore di lunghezza d'onda, quindi le fibre WLS. Per questo si va sull'**opzione A**:
  fibre nelle scanalature della lastra, con lo stesso percorso verso i PMT di oggi.
- **Fibre e lastra devono essere compatibili:** le BCF-9995XL di oggi assorbono fra 280 e 400 nm. Non vedono la luce di
  una plastica che emette a 425 nm (EJ-200, EJ-240).
- **Fodera nuova (utente):** non più mylar alluminato, ma Teflon, Tyvek o HDPE bianco, in lastre da 2 mm sui 6 lati
  interni, fissate con viti di plastica. Il MC usa già di serie il Teflon. Le dimensioni utili interne diventano
  ~956 × 356 × 96 mm.

## Decisioni aperte (per l'utente)

1. **Variante della lastra (opzione A):**
   - **A1:** scintillatore che emette nell'UV (~370 nm, tipo EJ-232, veloce), con le fibre BCF-9995XL di oggi. Non
     permette la separazione per forma. Se sta sul fondo, la lastra porta alle fibre anche il Cherenkov.
   - **A2:** plastica blu (EJ-200 veloce o EJ-240 lenta) con fibre verdi da 1 mm (BCF-91A o Y-11), stesso fascio da 37.
     A 490 nm la QE del PMT scende da ~0.28 a ~0.18.
   - **A3** (aggiunta il 4 dicembre, dopo la domanda su Super-K): lastra **non scintillante** che sposta la lunghezza
     d'onda, Eljen **EJ-286**. È a base PVT, con la scintillazione soppressa di oltre 100 volte (prima si chiamava
     EJ-299-27); assorbe a 355 nm, emette a 425 nm, decade in ~1.2 ns, efficienza quantica 92%. La usa Hyper-K in acqua.
     **Non dà il doppio segnale:** raccoglie più Cherenkov senza aggiungere scintillazione dai gamma, con la stessa
     logica delle fibre non scintillanti. Emette a 425 nm, quindi servono fibre verdi. Anche le fibre verdi hanno il
     nucleo di polistirene, che scintilla: per avere tutto il vantaggio servirebbero anche fibre non scintillanti (la
     domanda già fatta a Eljen).
   - **Super-K non usa EJ-286.** Dati dall'articolo del rivelatore, S. Fukuda et al., NIM A 501 (2003) 418, sezione
     sull'OD (PDF in ~/Downloads):
     - piastre quadrate di **acrilico**, 60 cm di lato e **1.3 cm** di spessore, drogate con **50 mg/L di bis-MSB**;
     - il PMT è infilato in un foro al centro della piastra; l'accoppiamento è per contatto fisico o in parte attraverso
       l'acqua;
     - assorbono l'UV e riemettono nel blu-verde; la luce raccolta è **×1.5** rispetto al PMT nudo; la costante di tempo
       del fluor è **4 ns**;
     - le piastre vengono da **IMB** (Becker-Szendy et al., NIM A 324 (1993) 363): sono in acqua da decenni;
     - la fodera è Tyvek 1073B, riflettività ~90% sopra 400 nm e ~80% a 340 nm.
   - **A3b:** lastra di acrilico con bis-MSB invece dell'EJ-286. Il PMMA non è aromatico e praticamente non scintilla:
     non scintillante per costruzione, e con decenni di immersione in acqua alle spalle. Il bis-MSB emette a ~420 nm,
     quindi anche qui servono fibre verdi.
   - Opzioni scartate: B (guida di luce verso PMT grandi) e C (PMT accoppiato direttamente alla faccia), incompatibili
     con la finestra da 8 mm. D (barra WLS lungo i bordi corti) messa da parte.
   - **E** (domanda dell'utente del 4 dicembre): **due lastre WLS sulle pareti corte** (36 × 10 cm ciascuna, 720 cm², il
     7.5% della superficie interna). Stima con la tanica vista come sfera integratrice (fodera diffusiva, corda media
     14.5 cm, acqua λ ~20 m): la frazione dei fotoni Cherenkov che entra nelle due lastre è ~43 / 58 / 68 / 82% con
     R = 0.90 / 0.95 / 0.97 / 0.99, cioè ~1400-2700 fotoni per un muone verticale. È simile al 45% che oggi entra nelle
     fibre (~900 cm² di superficie). Limiti:
     - una lastra WLS assorbe solo sotto ~400 nm (metà dei fotoni fra 300 e 600 nm);
     - in acqua ne intrappola ~54%;
     - la finestra da 8 mm non raccoglie la luce di una lastra di 36 × 10 cm senza un altro passaggio WLS (fibre lungo
       la lastra, verso il fascio).
     Da simulare nel MC se interessa.
     - **Gamma (4 dicembre):** la scintillazione dai gamma va col volume di materiale che scintilla e con la sua resa.
       Polistirene delle fibre in acqua oggi: ~26 cm³ (37 fibre × ~1 m × 0.69 mm²), a ~3000 fotoni/MeV. Lastra sul fondo:
       ~1730 cm³ con 5 mm. Due lastre sulle pareti corte: ~360 cm³ con 5 mm, ~144 cm³ con 2 mm. Se le lastre
       scintillassero (EJ-200, 10⁴ fotoni/MeV) sarebbe molto peggio di oggi: un elettrone Compton da ~1 MeV nella lastra
       dà più luce del Cherenkov di un muone. **Per E servono lastre WLS non scintillanti**: acrilico col bis-MSB come
       Super-K (in pratica zero scintillazione), oppure EJ-286 (~1% del PVT, ~100 fotoni/MeV: con ~14 volte il volume
       delle fibre, circa metà della scintillazione di oggi).
     - In più, con le lastre alle estremità le fibre lunghe ~1 m che attraversano la tanica non servono più: restano
       solo le fibre corte dalla lastra al PMT, con molto meno polistirene in acqua.
     - Resta il Cherenkov degli elettroni Compton nell'acqua, che non dipende dalla lettura.
   - **E2** (proposta dell'utente del 4 dicembre): **lastre WLS di acrilico alle estremità, rastremate direttamente su un
     cilindro da 8 mm accoppiato al PMT, senza fibre.** Correzione alla risposta precedente, che era troppo netta.
     - Le fibre usano poco la finestra: étendue del fascio di 37 fibre ~31 mm²·sr (nucleo, NA ~0.58), contro ~350 mm²·sr
       della finestra da 8 mm col grasso (n ≈ 1.5, emisfero intero): il ~9%.
     - Stima ottimistica per la lastra di acrilico + bis-MSB: ~29% dei Cherenkov assorbiti (58% entrati con R = 0.95,
       metà sotto 400 nm) × 0.9 (WLS) × 0.45 (intrappolati in acqua) × ~0.6 (arrivano al bordo superiore, altri bordi a
       specchio), cioè ~7% al bordo.
     - La rastrematura dal bordo (360 mm × spessore) al cilindro da 8 mm passa al massimo ~6 / 15 / 30% con spessore
       5 / 2 / 1 mm. Al PMT ~0.4 / 1.1 / 2% dei Cherenkov, contro 1.4% delle fibre nel MC ideale e ~0.7% probabile nella
       realtà.
     - **Con lastre sottili (1-2 mm) e una buona rastrematura può dare quanto le fibre o di più, senza scintillazione
       dai gamma.**
     - Da verificare: colorante sufficiente per assorbire l'UV in 1-2 mm; rastremature reali al 50-70% dell'ideale;
       contatto con la fodera (distanziali o specchio sui bordi).
     - Prova al banco proposta: lastra WLS di acrilico con rastrematura sul PMT da 8 mm e un LED UV, contro un tratto di
       fibre letto dallo stesso PMT. Oppure il MC.
   - (L'opzione delle sfere di quarzo sui PMT è stata tolta su richiesta dell'utente, 4 dicembre.)
2. **Scintillatore:** EJ-200 (veloce), EJ-240 (lento), EJ-232 (UV), o una plastica a discriminazione di forma (EJ-276).
3. **Spessore:** 2, 5 o 10 mm. Ne servono almeno ~3 per le scanalature; proposto 5 mm.
4. **Posizione:** sul fondo (proposta) o a metà profondità, dove stanno le fibre di oggi (come confronto).
   - Sul fondo, con fodera diffusiva, la lastra si può appoggiare; i distanziali servivano solo con l'alluminato.
   - La salita delle fibre fino al coperchio diventa ~9 cm: può servire spostare i pettini da ±380 a ~±330 mm per il
     raggio di curvatura (vedi la variante WBC).
5. **Passo delle fibre:** 8 mm su ±144 mm come oggi, oppure ~10 mm per coprire 36 cm di larghezza con le stesse 37.
6. **Fodera:** PTFE (proposto), Tyvek montato su HDPE, oppure HDPE bianco (più economico, ma riflette meno ed è un po'
   traslucido). Primo passo proposto: misurare la riflettività dei campioni in acqua.
   - **Perché conta tanto (4 dicembre, dal MC del testbeam col Teflon, elettrone al centro):** la luce nella tanica si
     svuota con τ ≈ 6 ns. Con una corda media di 14.5 cm (0.64 ns) vuol dire ~10% di perdita per corda, cioè **~10
     rimbalzi in media** prima che il fotone sparisca (fibre, fodera, acqua). Il 45% dei fotoni Cherenkov entra prima o
     poi in una fibra; ai PMT arriva l'1.1% (prima della QE).
   - Con il solo riflettore (R per rimbalzo) il numero medio di rimbalzi è ~1/(1 − R): 33 con R = 0.97, 11 con 0.91, 100
     con 0.99. La metà dei fotoni si perde dopo ln2/(−ln R) rimbalzi: 23, 7, 69.
   - Proposta: una prova veloce nel MC con `/wc/ottica/scalaRiflettivita` (esiste già) per misurare quanto cambia la
     luce con la riflettività.
7. **Scala della luce dell'acqua:** rimisurarla con la fodera nuova, per esempio coi muoni al LNGS prima e dopo il cambio.
   ε = 0.14 era misurato col prototipo alluminato.
   - **Fattore ~2 fra MC (ottica vera, cladding assorbente) e dati: il tubo di PMMA come candidato** (4 dicembre). Nel MC
     il PMMA (cladding e tubo di 10 cm) è trasparente a tutte le lunghezze d'onda (10 m). Lo spettro ai PMT nel MC
     (produzione e_vera) ha i percentili 10/50/90 a 418 / 448 / 501 nm. Un taglio netto a 410 / 420 / 430 / 440 nm
     toglierebbe il 5 / 15 / 31 / 47% dei fotoelettroni.
   - **Correzione dell'utente (4 dicembre): il tubo è di PMMA normale, e ci arriva la luce WLS delle fibre, non l'UV.**
     Fra 420 e 500 nm il PMMA normale è trasparente (assorbitore UV a ~380-390 nm; lunghezza d'attenuazione di metri
     nel blu-verde): su 10 cm al massimo qualche percento. **Il tubo è escluso come causa del fattore 2.**
   - **Candidati rimasti** (cose che il MC fa meglio della realtà):
     1. modi di cladding e del nucleo nelle fibre vere, in acqua e con curve strette (raggio minimo 5.7 mm nel
        `single`); col cladding assorbente il MC perde già il 27%;
     2. assorbimento del colorante WLS: 0.01 mm al picco nel MC, con 0.1 mm −19%;
     3. **alluminato della fodera in acqua**: l'alluminio può ossidarsi e perdere riflettività; con ~10 rimbalzi per
        fotone pesa molto. È il più facile da controllare: misurare la riflettività di un campione in acqua;
     4. accoppiamento al PMT: centratura del fascio sulla finestra da 8 mm, bolle nel grasso o nella colla;
     5. fibre danneggiate (una rotta dal lato −X al testbeam);
     6. QE e area efficace del PMT vero rispetto alla curva dell'H14603 nel MC.
   - Il "fattore 2" è calcolato rispetto a ~2 PE medi per PMT (statistica dei fotoni). Dalla frazione di zeri (analisi
     cieca) viene ~1.3-1.45; non si contraddicono, se la luce varia da evento a evento.
8. **Compatibilità con l'acqua** di plastiche, fibre e colla: prova di immersione dei campioni e domanda a Eljen (vedi
   sotto, risposta del 4 dicembre).
9. **Modifiche al MC (serve l'ok esplicito):**
   - geometria nuova `single_lastra` accanto alle altre;
   - materiale della lastra con un nome suo, non NIST (la tabella ottica sarebbe condivisa con i pannelli);
   - assorbimento UV della lastra accendibile e spegnibile;
   - lastra con scanalature e fibre, riusando il codice dei pannelli di Yale (scanalature, colla EJ-500, WLS);
   - nuovi codici d'origine dei fotoni (scintillazione nella lastra, Cherenkov nella lastra, Cherenkov riemesso dalla
     lastra);
   - una colonna con l'energia depositata nella lastra;
   - comandi `/wc/lastra/` (spessore, posizione, resa, tempo di decadimento, assorbimento UV, Birks);
   - fodera come parametro (`/wc/ottica/riflettore`: teflon, tyvek, hdpe_bianco).
10. **Configurazioni del MC:** C0 il prototipo di oggi (fodera Teflon nel MC), A1 e A2 sul fondo e a metà profondità,
    spessore 2, 5 e 10 mm.
11. **Campioni:**
    - prova breve per configurazione: 100 muoni e 10⁴ gamma, per misurare il tempo di calcolo;
    - poi ~2·10⁴ muoni di Hall A (angoli AGATA) e ~10⁶ gamma a righe per configurazione, sul Mac;
    - le produzioni grandi su Bouchet tramite Donatella.
12. **Analisi:**
    - fotoelettroni per evento col loro tempo e origine; Q_pronta (primi ~15 ns) e Q_coda (15-1000 ns);
    - il piano 2D per muoni e gamma;
    - quanto Cherenkov arriva alle fibre diretto e quanto riemesso dalla lastra;
    - efficienza sui muoni contro rate dei falsi (Hz) e tempo morto per τ_veto = 0.2-1 ms.
13. **Neutroni nel MC (facoltativo):** una sorgente di neutroni per vedere quanto la lastra li rivela (protoni di
    rinculo; con plastiche al ⁶Li o al ¹⁰B, o gadolinio nell'acqua, anche le catture).

## Compatibilità con l'acqua (risposta del 4 dicembre, da verificare)

- **Le plastiche** (EJ-200, EJ-240, EJ-232, EJ-276 a base PVT; fibre in polistirene) non si sciolgono e non si rovinano
  subito in acqua. I rischi sono a lungo termine:
  - opacizzazione: l'acqua diffonde nel polimero e, coi cicli di temperatura, forma microgocce che accorciano la
    lunghezza d'attenuazione;
  - microfessure dove la plastica è sotto tensione, per esempio nelle scanalature fresate (serve la ricottura dopo la
    lavorazione);
  - per le plastiche a discriminazione di forma, cariche di PPO, una stabilità da verificare.
- **Per la lastra con fibre ogni 8 mm** la luce fa solo qualche mm nella lastra prima di una fibra: una lunghezza
  d'attenuazione ridotta pesa poco.
- **La colla ottica (EJ-500, epossidica)** assorbe un po' d'acqua; può ingiallire o staccarsi. È il punto più debole.
  In alternativa le fibre si possono lasciare nelle scanalature senza colla: l'accoppiamento lo fa l'acqua, con meno luce.
- **Esperienza diretta:** le fibre BCF-9995XL del WC (polistirene) sono in acqua dalla BTF (giugno). Da controllare se la
  luce è calata nel tempo: ε = 0.14 (BTF, giugno, elettroni) e 0.10 (LNF, ottobre, muoni) non sono confrontabili
  direttamente, ma vale la verifica.
- **Proposta:** prova d'immersione di campioni (lastra, fibre incollate) nell'acqua del WC per qualche settimana, con
  resa e attenuazione misurate con una sorgente prima e dopo; e domanda a Eljen sull'immersione prolungata in acqua
  deionizzata di EJ-200 / EJ-240 / EJ-232 / EJ-500.

## Letteratura: plastiche in acqua negli esperimenti Cherenkov (ricerca del 4 dicembre)

- **Super-K, rivelatore esterno (dal 1996):** piastre WLS acriliche da 60 × 60 cm sui 1885 PMT da 8 pollici, pareti di
  Tyvek (secondo il design report di Hyper-K).
- **Hyper-K, rivelatore esterno (in costruzione):** piastre WLS **Eljen EJ-286**: base PVT, scintillazione soppressa
  >100 volte, assorbe a 355 nm ed emette a 425 nm, ~0.7 cm × 30-50 cm. Provate in acqua; luce ×2-2.6 rispetto al PMT
  nudo. Dati di invecchiamento in acqua non trovati.
- **SNO / SNO+:** contenitore di acrilico in acqua ultrapura; studi su microfessure, saturazione d'acqua, invecchiamento
  accelerato (40 giorni a 60 °C).
- **Auger, rivelatore di superficie (dal 2004):** fodera di Tyvek 1025-BL in 12 m³ d'acqua. Il segnale cala meno del 10%
  in 10 anni; la causa (riflettività della fodera, acqua, elettronica) non è separata.
- **XENONnT, veto per neutroni (tanica d'acqua al LNGS):** pannelli di **ePTFE da 1.5 mm**, riflettività >99% sopra
  ~300 nm. Il valore in acqua è in un'appendice di arXiv:2412.05264.
- **T2K ND280 FGD2, WAGASCI:** scintillatore di polistirene (PPO + POPOP, vernice TiO2, fibre Y-11 incollate nella
  scanalatura) accanto o dentro a bersagli d'acqua. Il contatto diretto con l'acqua non è confermato. La luce degli
  scintillatori di ND280 cala dello 0.9-2.2% l'anno, per cause non legate all'acqua.
- **Opacizzazione del PVT (ORNL/PNNL):** l'acqua permea la plastica e forma difetti; il danno cresce coi cicli di
  temperatura. Un incapsulamento deve far passare meno di ~10⁻⁴ g m⁻² d⁻¹ di vapore. Alcuni campioni restano stabili più
  di 10 anni, altri degradano in meno di 5. Un film di PMMA spruzzato ha protetto uno scintillatore usato in acqua
  (sensore alfa, NIM A 2018).
- **Scintillatore plastico dentro una tanica Cherenkov come secondo segnale:** nessun precedente trovato. Concetti
  vicini: taniche a strati separate da un foglio riflettente, scintillatore liquido in acqua (WbLS) sopra l'acqua,
  scintillatori fuori dalla tanica.

## Altre proposte rimaste aperte nella sessione (efficienza del testbeam)

- Modificare il notebook dell'utente (`WC_analisys_tool.ipynb`): correzione per cella; finestra 110-170 ns o agganciata a
  t_trig; passa-basso ordine 3 con taglio 0.15-0.20 e soglia −5/−6; piedistallo della carica largo quanto il gate
  (`GATE_PED_END_NS = 350`, `PED_WINDOW_NS = 100`); misura delle accensioni a caso; sottrazione della sagoma della base.
  Finora l'ha fatto l'utente stesso in parte.
- Controllare se nel notebook dell'utente la colonna X = −480 unisce run diverse.
- Soglia della carica presa dai punti neri (stessi eventi fuori dal segnale) e griglia rifatta così.
- Pannello con l'asse della carica in scala logaritmica fino a 10⁵ ADC·ns per la run 1508.
- Mettere la figura delle forme degli impulsi grandi (fibre contro acqua) nel notebook delle run dell'11 giugno.
- Produzione MC ai bordi (X = ±420, ±480), ~1.8 h per posizione.

## Materiali Luxium (ex Saint-Gobain/Bicron), letti il 4 dicembre

Pagina "optical plastic components" e i due datasheet (BC-800/802, BC-482A/484).

| | base, n | assorbe | emette | decadimento | attenuazione | note |
|---|---|---|---|---|---|---|
| BC-800 (UVT) | PMMA, 1.49 | trasparente da ~290 nm (2.54 cm) | — | — | — | guida di luce e radiatore Cherenkov |
| BC-802 (UVA) | PMMA, 1.49 | taglio a ~385 nm (2.54 cm) | — | — | — | guida per luce blu: il "PMMA normale" della bacchetta |
| BC-480 | PVT, 1.58 | 300-360 nm | 425 nm | 2.1 ns | non dato | "meglio dell'acrilico UVT come radiatore Cherenkov"; Cherenkov rivelabile da 260 nm |
| BC-484 | PVT, 1.59 | picco 376 nm (ε = 54000), ~310-410 | 428-430 nm | 3 ns | 350 cm | fatto per il BC-414 |
| BC-482A | PVT, 1.59 | picco 420 nm (blu) | 494 nm | 12 ns | 400 cm | per il BC-408/412: non per il Cherenkov UV |

- Lastre WLS da 1 mm (30 × 60 cm), 2 mm (45 × 101), 3 mm (63 × 101), 5 mm (63 × 203): la nostra lastra ci sta.
- Il PVT e' "unaffected by water".
- La pagina cita una perdita tipica del 75% del segnale per le barre WLS accoppiate in aria.
- La foto del BC-800 mostra una guida a coda di pesce: una lastra larga che si rastrema su un cilindro, cioe' la
  rastrematura di E2. E' pero' lunga quanto e' larga e lavora in aria, dove la riflessione totale inizia a 42° e non
  a 63°.
- **Da chiedere a Luxium:**
  - quanto scintillano BC-480 e BC-484 (la base PVT e' aromatica: conta per i gamma, obiettivo 2);
  - lo spettro d'assorbimento e la lunghezza d'attenuazione del BC-480.

## Prove BC-480 / BC-484 e luce lungo la tanica (4 dicembre sera)

Geometria `single_estremita` con la lastra allineata al foro e i bordi a specchio (`/wc/lastra/materiale bc480|bc484`,
PVT n 1.58/1.59, spettri del datasheet, quello del BC-480 supposto, senza scintillazione). Prove `*_prova5_*`, 600
muoni di Hall A per spessore, H10721.

| lastra | 1 mm | 2 mm | 3 mm | 5 mm | cattura (per 100 Cherenkov) | riemessi al PMT |
|---|---|---|---|---|---|---|
| acrilico + bis-MSB | 1.24 | 1.51 | 1.83 | 1.61 | 9-11 | 1.4-1.5% |
| BC-480 | 0.88 | 1.22 | 1.48 | 1.73 | 7-8 | 1.7-2.1% |
| BC-484 | 1.58 | 1.73 | 1.97 | 2.39 | 10-14 | 1.8-2.1% |
| fibre di oggi (PMT sul coperchio) | 9.4 | | | | 18 | ~6% |

PE per PMT, ±10% statistico. Il BC-484 e' il migliore: assorbe fino a ~415 nm e ha l'indice piu' alto. Il BC-480, con
lo spettro supposto che finisce a ~380 nm, cattura meno.

**La luce con le lastre e' locale.** Il PMT vicino al muone prende quasi tutto, quello lontano quasi niente. Dove
passa il muone (|x| a z = 0) e PE medi al PMT vicino / lontano:

| | 0-150 mm | 150-300 | 300-450 | 450-600 |
|---|---|---|---|---|
| fibre | 8.6 / 8.3 | 11.0 / 9.2 | 14.0 / 7.1 | 7.4 / 3.4 |
| BC-484 5 mm | 1.3 / 0.5 | 2.1 / 0.3 | 8.7 / 0.3 | 7.7 / 0.1 |
| acrilico 3 mm | 1.1 / 0.5 | 2.0 / 0.2 | 5.8 / 0.2 | 4.2 / 0.2 |

Le fibre corrono per tutta la tanica e raccolgono la luce dove nasce. Le lastre la vedono solo se nasce entro ~15-20 cm:
nella tanica il Cherenkov non arriva uniforme alle estremita'. Acqua e Teflon lo assorbono in qualche decina di cm di
cammino. Per questo l'A∩B ≥ 1 PE resta al ~20% anche con 2 PE medi per PMT. La stima a "sfera integratrice" del piano
supponeva una luce uniforme: per una tanica lunga e piatta (96 × 36 × 10 cm) non vale.

## Opzione F: lastra WLS sul fondo, senza fibre, rastremata sui PMT (4 dicembre sera)

Utente: "proviamo [...] la lastra in basso, pero' senza fibre, sempre con la rastrematura per connettersi ai PMT" (la
chiamava E1; nel piano non c'era). `/wc/lastra/posizione fondo`:
- lastra orizzontale sul fondo, 1 mm sopra la parete, larga 358 mm;
- a ogni estremita' una curva di 90° (raggio interno 40 mm, `/wc/lastra/raggioCurva`) e un tratto verticale centrato
  sull'asse del foro, poi la rastrematura di E2 sul cilindro da 8 mm;
- un pezzo solo, letto dai due PMT.

Specchio su bordi e rastrematura, facce grandi nude. Immagini in `Analysis_lastra/figure/geometria_F_*`.

Prove `*_fondo_rifl_bc484_prova6_*`, BC-484, 600 muoni di Hall A per spessore (~90 nell'acqua), H10721:

| spessore | PE per PMT | A∪B ≥ 1 | A∩B ≥ 1 | A∩B ≥ 2 | cattura (per 100 Cherenkov) | riemessi al PMT |
|---|---|---|---|---|---|---|
| 1 mm | 3.37 | 96% | 89% | 64% | 38 | 1.2% |
| 2 mm | 3.64 | 97% | 88% | 67% | 40 | 1.1% |
| 3 mm | 3.54 | 97% | 82% | 61% | 42 | 1.0% |
| 5 mm | 3.20 | 95% | 80% | 57% | 42 | 1.0% |
| fibre di oggi (fase 0) | 9.33 | 98% | 94.5% | 90% | 18 | ~6% |

- La luce e' **uniforme lungo la tanica**: i due PMT vedono 3-4 PE ovunque passi il muone (cala solo oltre |x| 450 mm).
- La lastra sul fondo **cattura il doppio delle fibre** (~40% contro 18%).
- Il limite e' il **trasporto**: solo l'1% dei riemessi arriva al PMT (fibre ~6%), cioe' la rastrematura da 358 mm a
  8 mm.
- Il risultato e' un terzo della luce delle fibre.
- **Non simulato**: la scintillazione del PVT del BC-484. Sul fondo la lastra e' attraversata da quasi tutti i muoni e
  dagli elettroni Compton, quindi una resa di scintillazione anche piccola pesa. Va chiesta a Luxium.

## E ed F con la guida a fettine verso un PMT grande (H13543, 18 × 18 mm), BC-484 ed EJ-286 (4 dicembre sera)

Utente: "proverei l'opzione E e F con il BC-484 (forse non scintillante) e il EJ-286. Guida di luce tagliata a fettine
per entrare nella finestra del fotocatodo". Contesto: delle fibre non scintillanti non si sa ancora se esistono; le
lastre EJ-286, con la scintillazione soppressa più di 100 volte, esistono.

**Modello** (`/wc/lastra/strisce`, `/wc/lastra/materiale ej286`):
- la lastra sale fino al pelo dell'acqua;
- sul bordo alto una fascia larga quanto le strisce fa da fotocatodo; il resto del bordo e' a specchio;
- la larghezza coperta e' N × w = min(358, 324/t) mm: 324 / 162 / 108 / 54 mm per 1 / 2 / 3 / 5 mm (strisce da 18 mm,
  N = 18/t, impilate su 18 × 18 mm);
- le strisce non sono costruite. Si suppone che la luce che entra in una striscia arrivi al PMT: la trasmissione delle
  strisce (curve, torsione, attraversamento del coperchio) va moltiplicata dopo, tipicamente 0.7-0.9;
- QE dell'H13543-200 = H10721-210 (stesso ultra bialkali, 130 mA/W a 400 nm). E = lastre alle estremita' allineate al
  foro; F = lastra sul fondo. Specchio sui bordi.

EJ-286 dal datasheet Eljen (rev. lug. 2021): PVT, n 1.58, assorbimento massimo 355 nm (una lastra da 5 mm assorbe tutto
da ~300 a ~395 nm), emissione 425 nm, 1.2 ns, resa quantica 92%.

Prove `*_fette*_prova7_*`, 600 muoni di Hall A per configurazione (~90-120 nell'acqua), MC ideale (senza scala della luce
dell'acqua). Riassunto in `Analysis_lastra/mc_fase1/riassunto_prova7_fettine.csv`.

| opzione | materiale | t [mm] | PE per PMT | muoni al centro (abs(x) < 15 cm) | PMT vicino / lontano | A∩B ≥ 2 PE | cattura | riemessi alle strisce |
|---|---|---|---|---|---|---|---|---|
| E | BC-484 | 1 / 2 / 3 / 5 | 50 / 39 / 41 / 28 | 27 / 25 / 19 / 15 | 89/11 … 51/6 | 92 / 88 / 79 / 75% | 14-19% | 44 / 35 / 30 / 22% |
| E | EJ-286 | 1 / 2 / 3 / 5 | 58 / 42 / 43 / 32 | 30 / 20 / 19 / 15 | 107/10 … 59/6 | 88 / 88 / 83 / 77% | 14-15% | 44 / 35 / 30 / 22% |
| F | BC-484 | 1 / 2 / 3 / 5 | 93 / 69 / 55 / 32 | 78 / 81 / 59 / 33 | 108/78 … 36/28 | 100 / 98 / 98 / 97% | 39-43% | 33 / 22 / 16 / 9% |
| F | EJ-286 | 1 / 2 / 3 / 5 | 108 / 73 / 57 / 34 | 103 / 67 / 52 / 40 | 126/91 … 38/31 | 99 / 100 / 100 / 95% | 37-40% | 33 / 22 / 16 / 9% |
| fibre di oggi (fase 0) | | | 9.3 | 8.6 | | 90% | 18% | 8% |

- Con la finestra 18 × 18 mm il limite di étendue sparisce per le lastre sottili. La lastra da 1 mm usa il 90% del
  bordo.
- F con 1 mm da' ~10 volte la luce delle fibre, uniforme lungo la tanica. E ha la luce locale (PMT lontano ~10%).
- BC-484 ed EJ-286 sono uguali entro la statistica. Lo spessore piu' sottile e' il migliore.
- **Da non dimenticare:**
  - il fattore di trasmissione delle strisce;
  - la geometria cambia: PMT da 33 × 33 mm sopra il coperchio, fessura nel coperchio, strisce in aria che convergono in
    ~15-20 cm;
  - il fattore MC/dati della luce dell'acqua (~0.14-0.23 per le fibre);
  - il buio dei PMT grandi;
  - i gamma: vanno simulati.

## Fettine costruite davvero (4 dicembre sera)

Utente: "si fai il MC corretto [...] LA GEOMETRIA È QUELLA DI WC [...] DESCRITTA NEL MC". `/wc/lastra/guida fettine`:
- il PMT H13543 (18 × 18 mm) sta allo stesso posto del PMT di oggi, sul coperchio a X = ±440 mm, a filo della parete
  esterna (foro quadrato da 19 mm, blocchetto di PVT, grasso);
- N = 18/t fettine larghe 18 mm, dello stesso materiale WLS della lastra, avvolte nello specchio con velo d'aria;
- le fettine convergono DENTRO la tanica nei 50 mm della rastrematura, in due tratti diritti: prima uno spostamento
  nello spessore (16.7 mm), poi la convergenza a ventaglio (33.3 mm);
- 20 µm d'acqua fra fettine vicine.

Immagini in `figure/geometria_F_fettine_1mm_*`. Prove `*_fettine_prova8_*`, 600 muoni per configurazione. Riassunto in
`mc_fase1/riassunto_prova8_fettine_costruite.csv`.

| opzione | materiale | t = 1 / 2 / 3 / 5 mm: PE per PMT | trasmissione rispetto alla fascia ideale | muoni al centro | A∩B ≥ 2 PE |
|---|---|---|---|---|---|
| F | BC-484 | 35 / 39 / 36 / 26 | 0.38 / 0.56 / 0.64 / 0.83 | 37 / 36 / 41 / 29 | 97-99% |
| F | EJ-286 | 41 / 40 / 34 / 23 | 0.38 / 0.54 / 0.60 / 0.66 | 48 / 39 / 35 / 23 | 96-100% |
| E | BC-484 | 14 / 18 / 21 / 21 | 0.27 / 0.46 / 0.50 / 0.74 | 7 / 8 / 8 / 10 | 54-69% |
| E | EJ-286 | 16 / 16 / 17 / 16 | 0.27 / 0.39 / 0.40 / 0.50 | 7 / 8 / 8 / 7 | 53-62% |
| fibre di oggi | | 9.3 | | 8.6 | 90% |

- **F con 1-3 mm da' ~35-40 PE per PMT, ~4 volte le fibre di oggi**, uniformi lungo la tanica.
- E resta locale: PMT vicino 25-38 PE, lontano ~3 PE, A∩B ≥ 2 PE ~55-70%.
- Le fettine sottili perdono di piu': con 1 mm passa ~1/3 della luce della fascia ideale, con 5 mm ~2/3-4/5. Il
  ventaglio e' ripido, ~78° per le fettine di bordo in 33 mm d'altezza. Le fettine da 1 mm fanno piu' riflessioni.
- Nella tanica di oggi l'altezza disponibile per far convergere le fettine e' il limite: in F e' al massimo ~58 mm
  sopra la curva da 40 mm.

## Fettine "a caramella" (4 dicembre sera)

Utente: "le fettine devono essere attaccate al bordo della lastra e poi mandate al PMT curvandole e ruotandole (tipo
caramella) [...] uno accanto all'altra a formare un quadrato di lato 18mm [...] 9 strisce di larghezza 18mm
equidistanziate". Il disegno annunciato non e' arrivato: fatto dalla descrizione. `/wc/lastra/guida fettine` ora e'
questa; la versione a pila (prova8) e' sostituita nel codice, i risultati restano sopra.

**Geometria:**
- N = 18/t fettine equidistanziate sul bordo, larghe 18 mm;
- ognuna sale ruotando di 90° sul proprio asse, in 20-30 mm;
- poi curva di piatto in una corsia orizzontale (corsie distanziate di t) e risale con curve concentriche fino al
  quadrato 18 × 18 mm sotto il PMT H13543 sul coperchio;
- raggi >= max(10 mm, 3t); tutto nei 50 mm sotto il coperchio.

Immagini `figure/geometria_F_caramella_2mm_*`. Prove `*_fettine_prova9_*`, riassunto
`mc_fase1/riassunto_prova9_fettine_caramella.csv`.

| opzione | materiale | t = 1 / 2 / 3 / 5 mm: PE per PMT | (a pila, prova8) | trasmissione rispetto all'ideale | A∩B ≥ 2 PE |
|---|---|---|---|---|---|
| F | EJ-286 | 8.5 / 13.5 / 16.3 / 12.4 | 41 / 40 / 34 / 23 | 0.08 / 0.19 / 0.29 / 0.36 | 92-100% |
| F | BC-484 | 8.8 / 13.7 / 14.2 / 13.3 | 35 / 39 / 36 / 26 | 0.10 / 0.20 / 0.26 / 0.42 | 86-93% |
| E | EJ-286 | 3.2 / 6.2 / 6.9 / 10.9 | 16 / 16 / 17 / 16 | 0.05-0.34 | 12-39% |
| E | BC-484 | 3.3 / 5.4 / 8.8 / 9.8 | 14 / 18 / 21 / 21 | 0.07-0.34 | 11-47% |
| fibre di oggi | | 9.3 | | | 90% |

**Nei 50 mm della tanica la caramella trasporta 2-5 volte meno della pila.**
- Torcere di 90° una fettina larga 18 mm in 2-3 cm inclina le facce larghe fino a ~30° vicino ai bordi.
- Le curve di piatto (R/t 3-10) e le corsie lunghe fino a ~17 cm fanno il resto.
- Tutte e due rompono la riflessione totale fra le facce larghe, che e' quella che tiene la luce in una fettina sottile:
  per questo le fettine sottili perdono di piu'.
- La pila piega le fettine nel proprio piano (di taglio), e la riflessione fra le facce larghe resta intatta.
- Una torsione efficiente vuole una lunghezza di varie volte la larghezza, che nella tanica non c'e'.

## Caramella con fettine piu' strette (4 dicembre sera)

Utente: "preferisco la 2", cioe' fettine piu' strette. `/wc/lastra/larghezzaFettina w`:
- 18/w colonne affiancate nel quadrato 18 × 18 mm, 18/t fettine per colonna;
- fettine equidistanziate sul bordo e alternate fra le colonne;
- ogni fettina si sposta in x verso la sua colonna mentre ruota;
- la copertura del bordo resta 324/t mm.

Corretto anche un errore: la torsione delle fettine con y < 0 veniva piu' corta del necessario. I risultati da 18 mm
sono stati rifatti e non cambiano.

Prove `*_prova10_*`, F con EJ-286, 600 muoni. Riassunto `mc_fase1/riassunto_prova10_fettine_larghezze.csv`. Immagini
`figure/geometria_F_caramella_w9_2mm_*`.

PE per PMT:

| larghezza fettine | t = 1 mm | 2 mm | 3 mm | 5 mm |
|---|---|---|---|---|
| 18 mm (1 colonna) | 8.5 | 13.6 | 16.5 | 12.3 |
| 9 mm (2 colonne) | 20.3 | 25.2 | 23.3 | 15.2 |
| 6 mm (3 colonne) | 29.7 | 31.3 | 29.1 | 15.7 |
| 4.5 mm (4 colonne) | **37.6** | **35.5** | 31.1 | 18.5 |
| pila (prova8) | 41 | 40 | 34 | 23 |
| fascia ideale | 108 | 73 | 57 | 34 |

- Trasmissione rispetto all'ideale con 4.5 mm: 0.35 / 0.49 / 0.55 / 0.54.
- A∩B ≥ 2 PE: 96-98%. Muoni al centro: ~35-38 PE.
- Piu' strette sono, meglio vanno. A 4.5 mm la caramella arriva alla pila: ~36-38 PE per PMT con 1-2 mm, ~4 volte le
  fibre di oggi.
- Anche con 4.5 mm la caramella rende circa il 40-50% dell'ideale: le perdite restanti sono nelle curve di piatto e
  nelle corsie lunghe.
- Con 1 mm servono 72 fettine da 4.5 mm per lato, con 2 mm 36: e' la costruzione che decide.

## Curva della lastra piu' corta, piu' altezza per le fettine (4 dicembre sera)

Utente: "si potrebbe rendere piu' dolce la curvatura se la parte della lastra curvata fosse piu' corta ci permetterebbe di
avere piu' spazio per la torsione". Opzioni nuove:
- `/wc/lastra/altezzaRastrematura 0`: con `fondo` le fettine partono subito dopo la curva della lastra, senza tratto
  verticale;
- `/wc/lastra/raggioFettine`: raggio delle curve delle fettine.

Prove `*_prova11_*`: F, EJ-286, fettine da 4.5 mm, curva della lastra 15 mm, fettine alte ~82 mm, 600 muoni. Riassunto
`mc_fase1/riassunto_prova11_curva_corta_raggi.csv`.

| raggio fettine | torsione | t = 1 | 2 | 3 mm |
|---|---|---|---|---|
| 10 mm | 56 mm | **43.7** | **40.5** | 27.2 |
| 15 | 46 | 39.3 | 38.6 | 27.2 |
| 20 | 36 | 39.0 | 33.7 | 27.6 |
| 25 | 28 | 34.7 | 31.3 | 24.4 |
| prima (curva 40, fettine in 50 mm, raggio 10) | 20-30 | 37.6 | 35.5 | 31.1 |

- Piu' altezza da' +15% con 1-2 mm: ~40-44 PE per PMT, ~4.5 volte le fibre.
- La perdita principale e' la **torsione**, non le curve: raggi piu' grandi rubano altezza alla torsione e peggiorano.
  10 mm bastano.
- Con 3 mm la curva della lastra da 15 mm (5 spessori) costa il 13%.

**Migliore finora:** EJ-286 1-2 mm sul fondo, curva della lastra 15 mm, fettine da 4.5 mm (72/36 per lato) che ruotano
in ~56 mm, raggi 10 mm, PMT H13543 sul coperchio.

## Muoni e gamma: fibre di oggi contro lastra EJ-286 con le fettine a caramella (4 dicembre sera)

Configurazione della lastra: EJ-286 sul fondo, 1 o 2 mm, curva 15 mm, fettine da 4.5 mm a caramella, raggi 10 mm,
H13543. 10⁶ gamma per configurazione (72.3 s di Hall A); muoni: 3222 nell'acqua per le fibre, ~600 per la lastra.
Notebook `Analysis_lastra/gamma_fettine.ipynb` (generatore `generatori/crea_nb_gamma_fettine.py`, figure in
`gamma_fettine/`).

| | PE per PMT | prima soglia senza gamma in 72 s | efficienza sui muoni li' | con ε = 0.23: soglia, efficienza |
|---|---|---|---|---|
| fibre scintillanti | 9.7 | A∩B ≥ 14 | 9.5% | ≥ 6, 0.7% (a ≤ 0.1 Hz: 17%) |
| fibre non scintillanti | 9.3 | A∩B ≥ 3 | 84.9% | ≥ 2, 36.9% |
| lastra EJ-286 1 mm | 44.8 | A∩B ≥ 8 | 92.2% | ≥ 3, **87.2%** |
| lastra EJ-286 2 mm | 38.2 | A∩B ≥ 7 | 94.1% | ≥ 3 con 1 gamma (0.014 Hz), 86.5% |

- La lastra vede anche piu' Cherenkov dei Compton (A∩B ≥ 2 PE: 6.6-9.4 Hz). Ma i gamma restano sotto ~7 PE nel PMT
  meno illuminato, mentre i muoni salgono a ~35-40: alzando la soglia i gamma spariscono prima dei muoni.
- Con la luce dei dati (ε = 0.23, ipotesi anche per la lastra) le fibre perdono la coincidenza (37%), la lastra tiene
  l'87%.
- La luce dei gamma che passano A∩B ≥ 2 PE con la lastra viene dal Cherenkov nell'acqua (75-86%) e nella lastra o nelle
  fettine (14-25%).
- **Limiti:**
  - 72 s di gamma: zero = < 0.016 Hz al 68%;
  - niente buio, e l'H13543 ha un fotocatodo 6.5 volte piu' grande;
  - la scintillazione residua dell'EJ-286 non e' simulata;
  - le fettine sono un modello.

## Produzione della notte 4-5 dicembre: lastra di EJ-286 da 1 mm (lanciata alle 23:55)

Utente: "Accendi la scintillazione e poi la riscaliamo di 100 volte. per i gamma facciamo il limite superiore come caso
pessimistico e anche i gamma di cattura delle pareti. procedi con entrambe le produzioni [...] Se vediamo che i risultati
sono interessanti facciamo grande statistica sul cluster YALE".

- **Scintillazione della lastra e delle fettine** (`/wc/lastra/scintillazione`, Origine 5 col ritardo): spettro
  d'emissione del colorante, 2.1 ns, Birks 0.126 mm/MeV.
  - Prova a 10000 fotoni/MeV: un muone da' 90 PE per PMT di scintillazione, cioe' 0.9 a 100 fotoni/MeV, contro 45 di
    Cherenkov.
  - A 10000 i gamma costano 10 ms ciascuno: la produzione e' a **1000 fotoni/MeV** e in analisi se ne tiene 1 su 10
    (= 100 fotoni/MeV).
- **Catture:** `gun_gammas_cattura_pareti_{fe,si}_wc.mac`, la scatola del WC al posto di quella dei pannelli. Flusso dal
  fit dei pannelli, ~5·10⁻⁷ γ/cm²/s = 0.0247 Hz, ognuna presa come se fosse tutto il flusso.
- **Script** `generatori/produzione_notte_20261205.sh`, tre fasi:
  1. 1 anno di muoni AGATA (8 × 2528);
  2. catture Fe e Si (4 × 50000 ciascuna);
  3. 1 ora di gamma a righe (9 × 5.55·10⁶).
  Poi esegue `produzione_notte.ipynb` (generatore `generatori/crea_nb_produzione_notte.py`, provato sui campioni brevi).
  Diario in `mc_fase1/notte_20261205.txt`.
- **Stima:** muoni ~45 min, catture ~30 min, righe ~4-5 ore.

### Risultati della produzione della notte (8 dicembre, statistica completa)

3 pezzi su 25 erano morti la notte per WSL01 (assorbimento WLS sotto il minimo dell'emissione): corretto in
`SingleModuleDetectorEstremita.cc` (lunghezza d'assorbimento 1e18 mm dove lo spettro d'assorbimento e' zero), uscite
fallite in `mc_fase1/falliti_WSL01/`, rilanciati l'8/12 (finiti alle 17:22). Notebook `Analysis_lastra/produzione_notte.ipynb`
(conclusioni nella sezione 6), figure in `Analysis_lastra/produzione_notte/`.

Statistica: muoni 365 giorni (3265 nell'acqua), gamma a righe 3611 s, catture 94 giorni ciascuna; fibre (f0c) 361 giorni
di muoni ma solo 72 s di gamma. MC ideale.

| configurazione | PE/PMT | punto a ~0.1 Hz | punto a ~0.01 Hz |
|---|---|---|---|
| lastra 1 mm, S = 0 | 43.7 | n = 6: 94.5%, 0.056 Hz | n = 8: 92.9%, 0.006 Hz |
| **lastra 1 mm, S = 100** | 44.6 | **n = 7: 93.7%, 0.090 Hz** | **n = 11: 90.7%, 0.007 Hz** |
| lastra 1 mm, S = 1000 | 52.8 | n = 28: 80.5%, 0.088 Hz | n = 40: 65.2%, 0.010 Hz |
| fibre scintillanti (oggi) | 9.7 | n = 7: 53.8%, 0.069 Hz | non raggiunto (72 s) |
| fibre non scintillanti | 9.3 | n = 3: 85.4%, < 0.016 Hz | non raggiunto (72 s) |

- Catture delle pareti ≤ 0.0013 Hz a 1 PE: trascurabili. Tempo morto < 0.002% a τ = 0.2 ms.
- ε = 0.23: lastra S = 100 a 3 PE 87.8% con 0.029 Hz; fibre non scintillanti 67.7% a 1 PE, 35.7% a 2 PE.
- La scintillazione residua dell'EJ-286 decide: a 1000 fotoni/MeV la lastra perde 13-25 punti.
- Da guardare: piattaforma a bassa carica dei muoni della lastra (0-20 PE, ~1e-6 Hz/PE).
- Prossimo passo, se deciso: grande statistica a Yale (commit + push, immagine nuova).
- **Somma A + B senza condizioni** (sezione 4c del notebook, 8/12): lastra S = 100 A + B ≥ 23 → 91.9% a 0.087 Hz, ≥ 41 →
  85.8% a 0.010 Hz (peggio di A∩B); fibre non scintillanti A + B ≥ 5 → 91.7% a 0.069 Hz (5 gamma in 72 s). Sulla somma,
  a ~0.1 Hz, lastra e fibre non scintillanti pari; i gamma della lastra arrivano a ~60-70 PE di somma.

## Bilancio della guida lastra -> fettine -> PMT (10 dicembre)

Strumenti nuovi del MC (utente: "ok" alla lista delle modifiche; tutti spenti di serie, regressione bit per bit
superata): ntupla `Destino` (`/wc/output/destinoFotoni true`, `src/DestinoFotoni.cc`), sorgenti
`gun_fotoni_lastra.mac` / `gun_fotoni_curva.mac` (spettro dell'EJ-286 nella lastra), `gun_muons_verticali_wc.mac`,
`/wc/lastra/rugosita`, `/wc/lastra/perditaRiflessione`, `/wc/lastra/veloSpecchio aria|acqua`,
`/wc/lastra/rugositaFettine` (in Geant4 rende lambertiano anche lo specchio: pessimistico). 38 mini-MC
(`Analysis_lastra/generatori/bilancio_guida.sh`), notebook `Analysis_lastra/bilancio_guida.ipynb` (conclusioni nella
sezione 4), figure in `Analysis_lastra/bilancio_guida/`.

Per 100 fotoni nati nella lastra piana (1 mm / 2 mm): escono subito dalle facce 47 / 47; persi nella lastra 18 / 25
(assorbimento 11 / 17, specchi dei fianchi 6 / 7); curva 4 / 8; fettine 16 / 8 (torsione 12 / 6); al PMT 15 / 12.

- Le fettine trasmettono il 29% di chi ci entra; con 1 mm il 41% viene respinto indietro da torsione e curve. Il
  passaggio blocchetto -> PMT va bene (97%).
- Facce della lastra: σα 1° → x0.70 (2 mm x0.74), 3° → x0.40; perdita 0.1% a urto → x0.87. Da misurare.
- Velo d'acqua sotto lo specchio x0.44 / x0.51: le fettine devono stare all'asciutto. Specchio R 0.98 → x1.18.
- Muoni verticali: 41.3 / 34.4 PE per PMT (MC ideale), la sorgente di fotoni riproduce la catena dei muoni.

Discussi lo stesso giorno (niente MC ancora, servono modifiche al codice e l'ok dell'utente): guida in PMMA
trasparente incollata (EJ-500) a una lastra piatta di EJ-286 (stima per una striscia dritta: all'asciutto 74% contro
82% del PVT, bagnata 35% contro 57%); guida "a pila" (18 strisce da 18 mm, S nello spessore e ventaglio tagliato nel
piano, niente torsione; disegni `figure/pila_*.png`, `generatori/disegna_pila.py`); vano asciutto rigido a ogni
estremita' con la tenuta sulla lastra bagnata (FEP o grasso PFPE, n <= 1.33: otticamente gratis; silicone ~-16%).
Dati Eljen: EJ-286 colato da 5 mm in su (60 x 101 cm), fogli sottili 1-2 mm fino a 50 x 50 cm (nella lista c'e'
l'EJ-280, non l'EJ-286); PVT ammorbidisce a 75 °C, uso sotto i 60 °C.

### Caramella e pila a confronto (10 dicembre, solo geometria)

Notebook `Analysis_lastra/confronto_guide.ipynb` (generatore `generatori/crea_nb_confronto_guide.py`), figure in
`Analysis_lastra/confronto_guide/`. La caramella e' ricostruita dal codice del MC, la pila e' la proposta (non nel MC).

- Stessa copertura del bordo per costruzione (324 mm² sul PMT): 90.5% con 1 mm, 45% con 2 mm.
- La caramella va in orizzontale (corsie fino a 148 mm), quindi deve ruotare di 90°. La pila non ruota, ma il suo
  ventaglio nel piano inclina le strisce di bordo fino a 78°: li' sono larghe davvero 3.8 mm su 18.
- Tetto del ventaglio della pila (biliardo 2D con pareti perfette = limite dell'étendue): 0.47 in media (0.21 al bordo,
  0.97 al centro); 0.58-0.59 col ventaglio su tutta l'altezza. Caramella nel MC, con tutte le perdite: 0.29.
- Le strisce di bordo della pila non possono fare meglio della caramella; il guadagno possibile (al massimo ~x1.6-2
  sulle fettine) viene dalle strisce centrali e dipende dai bordi tagliati (~25 rimbalzi per le strisce di bordo).
  Da mettere nel MC (serve l'ok), col ventaglio su tutta l'altezza.

### La pila nel MC (10 dicembre pomeriggio)

Utente: "mettila nel MC e fai i test che abbiamo fatto questa mattina anche per la pila e confrontiamo i risultati".
`/wc/lastra/guida pila` (18 strisce da 18 mm per lato con 1 mm, 9 con 2 mm; S nello spessore in
`/wc/lastra/altezzaSPila` 28 mm, poi ventaglio nel piano), `/wc/lastra/ventaglioPila sopraS | tutto` (tutto = ventaglio
su tutta l'altezza con strati alternati, pari poi dispari, se no le strisce vicine si compenetrano). Controllo delle
sovrapposizioni pulito; regressione della caramella identica bit per bit. 54 mini-MC (`generatori/bilancio_pila.sh`),
notebook `Analysis_lastra/bilancio_pila.ipynb`, figure in `Analysis_lastra/bilancio_pila/`, immagini
`figure/geometria_pila_*`.

- Asciutta, specchio R 90%, fotoni al PMT (1 mm): caramella 15.1%, pila 13.5%, pila alta 16.0%; muoni 41.3 / 38.2 /
  45.6 PE per PMT. Con 2 mm: 11.8% / 8.5% / 10.1%; 34.4 / 24.9 / 30.5 PE.
- Le strisce trasmettono il 26% e il 33% (tetto del ventaglio 47% e 59%); le strisce di bordo meno della caramella.
- Avvolgimento bagnato: caramella x0.44, pila x0.73, pila alta x0.77 (1 mm): bagnate 6.7% / 9.8% / 12.4%.
- Facce della lastra: la pila soffre di piu' (rugosita' 1°: x0.60 contro x0.70).
- Specchio R 98%: 17.9% / 17.7% / 19.9% (1 mm).
- Teflon al posto dello specchio sulle strisce (`/wc/lastra/incartoStrisce teflon`, `riflettivitaTeflon`; utente:
  "procedi con il teflon"; `generatori/bilancio_teflon.sh`, sezione 2b del notebook): asciutto, Teflon R 95-98% =
  specchio d'alluminio R 90% (1 mm: caramella 14.4-14.9%, pila 12.9-13.8%, pila alta 16.3-16.7%); bagnato peggio dello
  specchio (pila alta 9.8% contro 12.4%). Meglio di tutti lo specchio speculare R 98% (pila alta 19.9%).

### Efficienza sui muoni e falsi per guide e incarti (10 dicembre, stima)

`Analysis_lastra/tabella_guide.ipynb` (utente: "la classica tabella delle efficienza per i muoni e relativa rate di
fake per le diverse opzioni"): produzione della notte (caramella 1 mm, S = 100) riscalata evento per evento col
rapporto di trasmissione dei mini-MC. MC ideale: a falsi fissati tutte le opzioni asciutte uguali entro ~1 punto
(< 0.1 Hz: 92.7-93.8%; < 0.01 Hz: 89.9-90.5%). Con ε = 23%: < 0.1 Hz caramella alluminio 87.8%, pila alta alluminio
88.5%, pila alta specchio 98% 90.7%, caramella bagnata 76.7%, pila alta bagnata 84.2%; < 0.01 Hz 83.5 / 84.6 / 85.2 /
60.6 / 78.4%. Stima: per una tabella vera serve una produzione per opzione.

### Produzione su Bouchet della pila (10 dicembre)

Utente: "Prepara una produzione massiva muoni e gamma con l'opzione migliore per la pila ma senza bolla d'aria. La
faccio lanciare a Donatella". Lastra di EJ-286 da 1 mm, pila col ventaglio su tutta l'altezza, specchio R 98% con un
velo d'acqua (anche sui bordi della lastra), scintillazione prodotta a 1000 fotoni/MeV; 100 anni di muoni e 24 ore di
gamma a righe, nomi `pila_muoni_1mm` e `pila_gamma_1mm` in `docker/bouchet_lastre.sh`, istruzioni in
`docker/produzione_pila_bouchet.md`, ~650 ore di CPU (la pila gira ~2.6 volte piu' veloce della caramella). Riferimenti sul Mac con le stesse macro
(`Analysis_lastra/mc_pila_bouchet_rif/`): muoni 188 fotoni per PMT per muone nell'acqua (la caramella d'alluminio 153),
gamma 14803 eventi e 120126 fotoni per 1e6. Con la sorgente di fotoni: pila alta 98% bagnata 18.65% (asciutta 19.86%),
caramella 98% bagnata 11.8%. Stima della tabella: ε = 23%, < 0.1 Hz 90.1%, < 0.01 Hz 84.1%.

### Produzione su Bouchet della caramella: risultati (11 dicembre)

File uniti `lastra_{muoni,gamma}_{1,2}mm_unito.root` (commit f3dc099, caramella con alluminio 90% e velo d'aria, 100
anni di muoni AGATA e 24 ore di gamma a righe per spessore; sul cloud in `nmv-data/WC/MC_LNGS/`), analisi in
`Analysis_lastra/produzione_bouchet.ipynb` (generatore `generatori/crea_nb_produzione_bouchet.py`, conteggi per evento
in `produzione_bouchet/cache/`). Riproduce la notte entro la statistica (1 mm, S = 100: 45.0 PE per PMT contro 44.6,
gamma A∩B ≥ 7 0.0975 ± 0.0011 Hz contro 0.092 ± 0.005). MC ideale, A∩B, S = 100 fotoni/MeV:

| falsi (gamma a righe) | 1 mm | 2 mm |
|---|---|---|
| < 0.1 Hz | ≥ 7 PE, 94.1% | ≥ 8 PE, 92.8% |
| < 0.01 Hz | ≥ 11 PE, 91.2% | ≥ 11 PE, 90.4% |
| < 0.001 Hz | ≥ 15 PE, 88.4% | ≥ 14 PE, 88.1% |

Con S = 0 i due spessori sono pari (91.0% a < 0.001 Hz); la scintillazione pesa di piu' col 2 mm (S = 1000, < 0.01 Hz:
65.9% contro 52.7%): il 1 mm resta la scelta. Con ε = 23%: 1 mm 88.3 / 84.5 / 79.8%, 2 mm 86.7 / 81.5 / 74.5% (la stima
della tabella delle guide, 87.8 / 83.5%, e' confermata). Somma A + B peggio della coincidenza (1 mm: 92.3 / 86.7 /
78.4%). Catture delle pareti (dalla notte, 1 mm) 3-6% dei falsi con S = 100; tempo morto < 0.002% a 0.2 ms.

### Pila su Bouchet (15 dicembre) e produzione delle catture (16 dicembre)

La pila da 1 mm (specchio 98% con velo d'acqua) e' arrivata il 15/12 (`lastra_pila_{muoni,gamma}_1mm_unito.root`,
commit 72bb53a) ed e' nella sezione 10 di `Analysis_lastra/produzione_bouchet.ipynb`: +24% di luce (55.7 contro 45.0 PE
per PMT, S = 100), ma anche i gamma. MC ideale, A∩B, falsi < 0.1 / 0.01 / 0.001 Hz: pila 94.3 / 92.0 / 89.8%,
caramella 94.1 / 91.2 / 88.4%; con ε = 23% pila 91.0 / 88.4 / 82.3%, caramella 88.4 / 84.6 / 79.9%. Con le 4 taniche
vicine (sezione 10e, punto di lavoro): MC ideale 98.6% contro 98.5%, ε = 23% 96.2% contro 93.5%. Tempo morto
trascurabile (al punto di lavoro < 0.01% per tanica con τ = 1 ms). La guida resta nella plastica della lastra: niente
guida in PMMA (utente, 16/12).

Gamma di cattura di neutroni (16/12): una produzione su Bouchet era stata preparata, 10 anni per sorgente (Fe e Si
delle pareti) col WC da solo, per caramella e pila. Tolta il 17/12 prima di lanciarla: non era il setup del LNGS. La
sostituisce la produzione del 17/12 qui sotto.

### Neutroni di Sala A con la lastra, da sola e sopra i pannelli (16-17 dicembre)

Sorgenti dei neutroni del passo B (termici, epitermici, veloci di Belli 1989, neutroni dei muoni nella roccia), un anno
per sorgente, girate sul Mac (`Analysis_lastra/generatori/mc_neutroni_lastra.sh`): WC da solo con caramella 1 e 2 mm e
pila 1 mm (`single_estremita`), e WC con caramella 1 mm o pila 1 mm sopra i tre pannelli di Yale come al LNGS (geometria
nuova `single_estremita_pan3`, pannelli senza ottica). Analisi nelle sezioni 7b, 11 e 12 di
`Analysis_lastra/produzione_bouchet.ipynb`, conclusioni 35-40:
- ~44 eventi al giorno con luce nel WC, quasi tutti catture; sotto lo 0.01% dei falsi dei gamma a righe a tutti i punti
  di lavoro: trascurabili. Con i pannelli sotto, il WC vede qualche neutrone con piu' luce (A∩B ≥ 5 PE 1.3 contro 0.5 al
  giorno con la caramella), ancora trascurabile;
- nei pannelli 21-23 al giorno sopra 1.8 MeV e 1.4-1.8 al giorno nella finestra dell'eccesso, come col WC a fibre: il
  readout del WC non cambia il fondo dei pannelli;
- coincidenze WC (A∩B ≥ 3 PE) + un pannello 0.23 al giorno, con tutti e tre i pannelli 2·10⁻⁴ al giorno.

### Produzione del setup del LNGS col WC a pila, tutte le sorgenti (17 dicembre)

Richiesta dell'utente (17/12), quattro punti: setup del LNGS col WC a pila; pannelli con la sola mappa della luce; tutta
la fisica che si sa descrivere, per WC e tre pannelli; statistica sufficiente. Piano approvato ("approvo. procedi"):
fisica adronica per tutte le sorgenti, gamma a righe 24 ore, radioattivita' dei PMT per Bq, neutroni su Bouchet con
G4NDL. Geometria `single_estremita_pan3` (lastra 1 mm, pila, sopra i tre pannelli di Yale come al LNGS), fisica
QGSP_BIC_HP con i neutroni termici e ntuple `Depositi`/`Catture` (non per i gamma a righe).

13 sorgenti, `docker/bouchet_lngs_pila.sh` (istruzioni `docker/produzione_lngs_pila_bouchet.md`): muoni 100 anni; gamma a
righe 24 ore (scatola dei pannelli, 20608 Hz; il radon nella sala e' gia' nelle righe di 214Pb/214Bi al livello di
Haffke); gamma di cattura di calcestruzzo, acciaio e banco 10 anni (CapGam del 3/12 x 1.08e-6 n/cm²/s x 73600 cm²);
neutroni termici, epitermici, veloci 10 anni e dei muoni 1000 anni; beta del 214Bi sulle superfici esterne di WC e
pannelli (`gun_elettroni_radon_superfici.mac`, da `produzione_hallA/crea_macro_radon_beta.py`: 0.87215 Hz per Bq/m²);
gamma di K, Th, U dei PMT (1e7 ciascuna, per Bq per PMT). G4NDL non e' nell'immagine `577dff2`: `docker/bouchet_g4ndl.sh`
lo scarica e lo monta con `APPTAINER_BIND`.

Prova sul Mac di tutti gli script (17/12, `Analysis_lastra/mc_lngs_pila_rif`, apptainer e sbatch finti): 26 pezzi senza
errori; muoni 189 fotoni per PMT per muone nell'acqua (pila del 10/12: 188); numeri di riferimento in
`docker/controlla_lngs_pila.py`. Stima ~220 ore di CPU, 350 pezzi, 74 GB di pezzi; unione con i filtri nuovi di
`docker/unisci_pezzi.py` (`--filtro-pannelli 0.3` per i gamma a righe, `--emin-depositi-kev 1` per le altre) ~18 GB.
`dividi_eventi_tempo.py` lavora anche sui file uniti (EventID_globale), con gli stessi gruppi dei pezzi.
Limiti noti: niente sciami di muoni (un muone per evento); attivita' dei PMT H13543 non misurata (si normalizza per Bq);
un gamma per decadimento nei PMT (niente coincidenze della catena); l'eccesso dei pannelli resta ~2.5 volte sopra il
MC (catture comprese, 16/12).
