#ifndef CatenaOttica_h
#define CatenaOttica_h 1

#include "globals.hh"

class G4Step;

// Contabilita' della catena ottica del WC, evento per evento (2026-11-26,
// richiesta dell'utente: capire in quale anello si perdono i fotoni).
//
// Di serie SPENTA: niente cambia nella fisica ne' nelle ntuple. Si accende con
//   /wc/output/catenaFile percorso.csv     (prima di /run/beamOn)
// e richiede /wc/output/photonOrigin true (l'origine "Cherenkov in acqua"
// passa dai fotoni assorbiti dalla WLS ai fotoni riemessi). Scrive una riga per
// evento nel CSV (in multithread un file per thread: percorso_tN.csv).
//
// Fotoni seguiti: SOLO quelli della catena del Cherenkov nell'acqua (origine
// CherenkovAcqua): i fotoni Cherenkov nati in WaterPhys e i fotoni WLS che
// ne discendono. Per ognuno si conta la nascita e la fine:
//  - Cherenkov dell'acqua: nati (tutti, e sotto 400 nm), e dove finiscono:
//    assorbiti nell'acqua, sul rivestimento (bordo acqua->serbatoio), nei
//    supporti di HDPE, assorbiti dalla WLS nel nucleo, assorbiti nel nucleo
//    (non WLS) o nel cladding, arrivati al PMT, altro;
//  - riemessi dalla WLS: nati, e dove finiscono: al PMT dopo essere rimasti
//    nel nucleo ("core") o dopo un tratto nel cladding ("clad": > 1 mm di
//    percorso cumulato nel cladding, i modi di cladding), assorbiti nel
//    nucleo, nel cladding, riassorbiti dalla WLS, morti fuori dalla fibra
//    (usciti), altro.
namespace CatenaOttica {
  void CreaComandi();                 // /wc/output/catenaFile (da EventAction::CreateCommands)
  G4bool Attiva();
  void InizioEvento();
  void Passo(const G4Step* step);     // da SteppingAction, per i fotoni ottici
  void FineEvento(G4int eventID);
}

#endif
