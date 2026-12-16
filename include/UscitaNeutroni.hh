#ifndef UscitaNeutroni_h
#define UscitaNeutroni_h 1

#include "globals.hh"

class G4Step;

// Uscita per i neutroni (passo B dello studio dell'eccesso dei pannelli, ok dell'utente 2026-12-16: "Procedi con il
// passo B"). Va con la fisica adronica di /wc/physics/neutroni (PhysicsList.hh), ma funziona anche senza.
//
// Di serie SPENTA: niente cambia nella fisica ne' nelle ntuple, e non usa numeri casuali. Si accende con
//   /wc/output/neutroni true              (prima di /run/beamOn)
// e aggiunge due ntuple dopo "Run" (e dopo "Destino", se c'e'):
//
// "Depositi": una riga per grappolo di energia in un volume. I passi con energia di un evento si ordinano nel tempo,
// volume per volume; un grappolo comincia al primo passo e prende tutti quelli entro /wc/output/finestraDepositi
// (di serie 1000 ns) dal suo inizio; il primo passo dopo la finestra ne apre un altro. Serve perche' con i neutroni lo
// stesso evento ha depositi a tempi molto diversi (rinculi subito, catture dopo centinaia di microsecondi), che nei
// dati sono trigger diversi. Colonne:
//   0 EventID  1 Volume (0/1/2 scintillatore del pannello alto/mezzo/basso, 3 acqua del WC, 4 plastica delle lastre
//   di single_estremita)  2 T_ns: tempo del primo passo del grappolo (dall'inizio dell'evento)  3 Durata_ns: ultimo
//   passo - primo  4 Edep_MeV  5 Edep_nuclei_MeV: la parte di Edep da protoni, alfa, ioni, pioni e depositi locali dei
//   neutroni (cioe' non da e+-, gamma, mu+-)  6 Evis_MeV: energia visibile con la legge di Birks (sotto)
//   7 Evis_nuclei_MeV: la parte di Evis dei nuclei  8-10 X, Y, Z [mm]: baricentro dell'energia, nel sistema del mondo
// Per confrontare coi dati, la cui scala e' tarata sugli elettroni dei gamma (e il MC dei gamma e dei muoni usa Edep):
// energia equivalente = (Edep - Edep_nuclei) + Evis_nuclei, cioe' elettroni come depositati e nuclei spenti.
//
// "Catture": una riga per neutrone catturato (processo nCapture..., "nCaptureHP" con QGSP_BIC_HP). Colonne:
//   0 EventID  1 T_ns  2-4 X, Y, Z [mm]  5 Volume: come sopra, piu' 5 resto del pannello (housing, incarto, fibre,
//   aria dell'involucro), 6 resto del WC e del mondo che non e' aria (serbatoio, fibre, PMT, ...), 7 aria
//   6 Z_nucleo, 7 A_nucleo: il nucleo PRODOTTO (bersaglio + 1 neutrone), -1 se il modello non lo restituisce
//   8 N_gamma: gamma emessi nella cattura  9 E_gamma_MeV: la loro energia totale (per vedere se la cascata conserva
//   l'energia: con le tabelle di G4NDL di serie non sempre; /process/had/particle_hp/use_photo_evaporation true usa
//   la diseccitazione di Geant4, che la conserva)
//
// Energia visibile. Nei volumi di scintillatore: dE_vis = dE / (1 + kB dE/dx) passo per passo, come G4EmSaturation
// (che pero' vuole la costante di Birks sul materiale, e metterla sull'EJ-200 cambierebbe la scintillazione ottica dei
// pannelli con /wc/panel/optics true). kB e' quella del materiale se c'e' (le lastre: 0.126 mm/MeV), se no, per i
// pannelli, /wc/output/birksPannelli (di serie 0.126 mm/MeV, come le fibre e le lastre). La parte non ionizzante
// (rinculi fermati nel passo) si spegne con il percorso di un protone della stessa energia: per i rinculi di carbonio
// e' un po' troppo poco spegnimento. Nell'acqua Evis = Edep (non scintilla).
namespace UscitaNeutroni {
  void CreaComandi();                 // /wc/output/neutroni, finestraDepositi, birksPannelli (da EventAction)
  G4bool Attiva();
  void CreaNtuple();                  // da RunAction::BeginOfRunAction, una volta, prima di aprire il file
  void InizioEvento();
  void Passo(const G4Step* step);     // da SteppingAction, per tutti i passi tranne i fotoni ottici
  void FineEvento(G4int eventID);     // da EventAction::EndOfEventAction, sempre (anche con onlyActive)
}

#endif
