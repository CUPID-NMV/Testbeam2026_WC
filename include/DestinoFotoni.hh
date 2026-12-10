#ifndef DestinoFotoni_h
#define DestinoFotoni_h 1

#include "globals.hh"
#include <vector>

class G4Step;

// Destino dei fotoni nella guida di luce della geometria single_estremita (2026-12-10, utente: "ok" alla lista delle
// modifiche per il bilancio della guida lastra -> fettine -> PMT).
//
// Di serie SPENTO: niente cambia nella fisica ne' nelle ntuple, e non usa numeri casuali. Si accende con
//   /wc/output/destinoFotoni true          (prima di /run/beamOn)
// e aggiunge l'ntupla "Destino" (la quarta, dopo "Run"): una riga per ogni fotone ottico NATO nella plastica della
// guida (materiali "WC_Lastra...": lastra, curva, fettine, blocchetto), cioe' i riemessi dal colorante WLS, il
// Cherenkov e la scintillazione nella plastica, e i primari di una sorgente di fotoni (gun_fotoni_*.mac).
// Colonne:
//   0 EventID  1 TrackID  2 ParentID
//   3 Nascita: 0 primario, 1 riemesso dal WLS, 2 Cherenkov, 3 scintillazione, 4 altro
//   4 Tratto_nascita (codici sotto)  5-7 X0, Y0, Z0 [mm]  8 Lambda0_nm
//   9 Esito: 0 arrivato al PMT (entrato nel vetro, prima della QE), 1 assorbito dalla plastica, 2 riassorbito dal WLS
//     (diventa un altro fotone, con ParentID = questo TrackID), 3 assorbito su una superficie dalla parte della plastica
//     (specchio, o /wc/lastra/perditaRiflessione), 4 assorbito nell'acqua, 5 assorbito sul rivestimento della tanica,
//     6 assorbito su uno specchio dalla parte dell'acqua, 7 altro (uscito dal mondo, ...)
//   10 Tratto_fine  11-13 Xf, Yf, Zf [mm]
//   14 Tratti_visitati: maschera di bit, bit k = tratto k
//   15 Fettina: indice della prima fettina in cui e' entrato (0..N-1, lato +X e lato -X hanno gli stessi indici), -1 mai
//   16 Tratto_uscita: tratto da cui e' uscito la prima volta dalla plastica nell'acqua, -1 mai  17-19 Xu, Yu, Zu [mm]
//   20 L_mm: percorso totale
// Tratti: 0 acqua, 1 lastra piana (sul fondo), 2 curva della lastra, 3 tratto verticale o rastrematura, 4 fettine,
// torsione (salita diritta ruotando), 5 fettine, curve di piatto e corsie (|y| > yc), 6 fettine, convergenza finale
// (|y| <= yc, sopra la torsione), 7 blocchetto/bacchetta nel coperchio, 8 grasso e PMT, 9 altro (aria dei bordi, ...).
namespace DestinoFotoni {
  void CreaComandi();                 // /wc/output/destinoFotoni (da EventAction::CreateCommands)
  G4bool Attivo();
  void CreaNtupla();                  // da RunAction::BeginOfRunAction, una volta, prima di aprire il file
  void InizioEvento();
  void Passo(const G4Step* step);     // da SteppingAction, per i fotoni ottici
  // dalla costruzione delle fettine: quota di fine torsione di ogni fettina (lato +X; il lato -X e' lo specchio
  // (x, y) -> (-x, -y)) e la |y| sotto la quale comincia la convergenza finale
  void RegistraFettine(const std::vector<G4double>& zFineTorsione, G4double yc);
}

#endif
