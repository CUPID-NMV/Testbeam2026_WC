#ifndef OrigineFotone_h
#define OrigineFotone_h 1

#include "G4VUserTrackInformation.hh"
#include "globals.hh"

// Da dove viene un fotone ottico (2026-11-10). Ogni fotone ottico riceve alla
// nascita l'origine della sua catena; i fotoni riemessi dal WLS la ereditano
// dal fotone assorbito. Per la scintillazione del nucleo delle fibre del WC
// porta anche il ritardo di emissione: il tempo del fotone meno quello del
// passo che l'ha prodotto (decadimento della scintillazione, piu' la frazione
// del passo, ~ps).
//
// Serve a digit_daq.py per riscalare resa e tempi della scintillazione delle
// fibre senza rifare Geant4: si tiene ogni fotone di scintillazione con
// probabilita' S (resa S volte quella della produzione) e se ne ritira il
// ritardo da un altro profilo.
//
// Si accende con /wc/output/photonOrigin true (di serie spento: nell'ntupla
// "Fotoni" Origine = -1 e Ritardo_scint_ns = 0). Non usa numeri casuali:
// acceso o spento, la fisica e i fotoni sono gli stessi.
//
// Dal 2026-11-18 il fotone porta anche la CATENA della particella carica che
// l'ha emesso (OrigineCatena qui sotto): il volume e il processo
// dell'interazione del neutro (di solito il gamma) che ha messo in moto la
// prima particella carica della catena. Serve a dire se gli elettroni Compton
// che fanno luce nell'acqua nascono nell'acqua o fuori. Colonne
// Vol_catena e Proc_catena dell'ntupla "Fotoni" (-1 se non c'e').
class OrigineFotone : public G4VUserTrackInformation {
public:
  enum Codice {
    Ignota         = -1,
    CherenkovAcqua =  0,   // Cherenkov nell'acqua (WaterPhys)
    ScintFibra     =  1,   // scintillazione nel nucleo delle fibre del WC ("core")
    CherenkovFibra =  2,   // Cherenkov nel nucleo delle fibre del WC
    Altro          =  3,   // tutto il resto (rivestimenti, HDPE, pannelli, ...)
    CherenkovLastra =  4,  // Cherenkov nell'acrilico di lastre, rastremature e bacchette (single_estremita, 2026-12-04)
    ScintLastra    =  5    // scintillazione della lastra di PVT e delle fettine (single_estremita, 2026-12-05), col ritardo
  };

  OrigineFotone(G4int origine, G4double ritardo, G4int volCatena = -1, G4int procCatena = -1)
    : G4VUserTrackInformation("OrigineFotone"), fOrigine(origine), fRitardo(ritardo),
      fVolCatena(volCatena), fProcCatena(procCatena) {}
  ~OrigineFotone() override = default;

  G4int    Origine() const { return fOrigine; }
  G4double Ritardo() const { return fRitardo; }   // unita' interne di Geant4
  G4int    VolCatena() const { return fVolCatena; }    // OrigineCatena::Volume
  G4int    ProcCatena() const { return fProcCatena; }  // OrigineCatena::Processo

  // /wc/output/photonOrigin (definito in EventAction.cc, con /wc/output/onlyActive)
  static G4bool Attiva();

private:
  G4int    fOrigine;
  G4double fRitardo;
  G4int    fVolCatena;
  G4int    fProcCatena;
};

// La catena di una particella carica (2026-11-18, con /wc/output/photonOrigin).
// Una particella carica prodotta da un neutro (Compton, fotoelettrico, coppia
// di un gamma) apre una catena: volume e processo di quell'interazione. Le
// cariche prodotte da una carica (raggi delta, ...) la ereditano. Le cariche
// prodotte dal primario carico (muone) aprono una catena "dal primario"; i
// fotoni emessi dal primario stesso hanno Processo = Primario e il volume del
// passo in cui sono nati.
class OrigineCatena : public G4VUserTrackInformation {
public:
  enum Volume {
    Acqua             = 0,   // WaterPhys
    NucleoFibra       = 1,   // "core" delle fibre del WC
    RivestimentoFibra = 2,   // cladding delle fibre del WC (G4_PLEXIGLASS)
    Serbatoio         = 3,   // pareti di HDPE (TankPhys; il Teflon e' una superficie ottica)
    SupportiHDPE      = 4,   // pettini, supporti e passanti di HDPE
    PMT               = 5,   // vetro dei PMT
    Pannelli          = 6,   // qualunque volume dei pannelli (involucro compreso)
    Aria              = 7,   // il mondo
    AltroVolume       = 8,
    Lastra            = 9    // lastre WLS, rastremature e bacchette (single_estremita, materiali "WC_Lastra...")
  };
  enum Processo {
    Compton          = 0,
    Fotoelettrico    = 1,
    Coppia           = 2,
    AltroNeutro      = 3,    // un'altra interazione di un neutro
    DalPrimarioCarico = 4,   // prodotta dal primario carico (raggi delta del muone, ...)
    Primario         = 5     // solo per i fotoni: emessi dal primario carico stesso
  };

  OrigineCatena(G4int volume, G4int processo)
    : G4VUserTrackInformation("OrigineCatena"), fVolume(volume), fProcesso(processo) {}
  ~OrigineCatena() override = default;

  G4int Volume() const { return fVolume; }
  G4int Processo() const { return fProcesso; }

private:
  G4int fVolume;
  G4int fProcesso;
};

#endif
