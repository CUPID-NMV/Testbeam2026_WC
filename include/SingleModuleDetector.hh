#ifndef SingleModuleDetector_h
#define SingleModuleDetector_h 1

#include "G4VUserDetectorConstruction.hh"
#include "globals.hh"

class G4VPhysicalVolume;
class G4LogicalVolume;
class G4Material;
class G4GenericMessenger;

class SingleModuleDetector : public G4VUserDetectorConstruction
{
public:
  // pannelli = true: sotto il serbatoio i tre pannelli di scintillatore del
  // montaggio al LNGS (geometria "single_pan3", ScintPanel); di serie non ci sono.
  // estremita = true: geometria "single_estremita" (2026-12-04, opzione E2 del piano della lastra): stessa tanica e
  // stessi PMT, niente fibre, lastre di acrilico WLS sulle pareti corte rastremate su un cilindro da 8 mm
  // (SingleModuleDetectorEstremita.cc)
  SingleModuleDetector(G4bool pannelli = false, G4bool estremita = false);
  virtual ~SingleModuleDetector();

  virtual G4VPhysicalVolume* Construct();
  virtual void ConstructSDandField();

private:
  // lastre, rastremature, bacchette e PMT della geometria single_estremita
  void CostruisciEstremita(G4LogicalVolume* logicWorld, G4LogicalVolume* logicWater, G4VPhysicalVolume* physWater,
                           G4Material* glass,
                           G4double xPMT, G4double zPMT, G4double waterX, G4double waterY, G4double waterZ);

  G4bool fPannelli;
  G4bool fEstremita;
  // Ottica del prototipo, da macro PRIMA di /run/initialize (2026-11-25):
  //   /wc/ottica/riflettore teflon | mylar_al   rivestimento interno del serbatoio (di serie teflon, come prima)
  //   /wc/ottica/raccordo true | false          fibre fuori dall'acqua in un tubo di PMMA di 10 cm, incollate,
  //                                             grasso ottico sul PMT (di serie false: foro d'aria di 9 mm, come prima)
  //   /wc/ottica/scalaRiflettivita S            moltiplica la riflettivita' del rivestimento (di serie 1)
  G4String fRiflettore;
  G4bool fRaccordo;
  G4double fScalaR;
  G4double fScalaAbsAcqua;   // fattore sulla ABSLENGTH dell'acqua (di serie 1)
  G4double fAssClad;         // lunghezza d'assorbimento del cladding delle fibre (0 = di serie, 10 m)
  G4GenericMessenger* fMessenger;
  // Lastre della geometria single_estremita, da macro PRIMA di /run/initialize (/wc/lastra/, solo in quella geometria)
  G4double fSpessore;        // spessore delle lastre in mm (di serie 2)
  G4double fAltRastr;        // altezza della rastrematura in mm (di serie 50): la lastra rettangolare e' alta 99 - questa
  G4double fAssPicco;        // lunghezza d'assorbimento del WLS (bis-MSB) al picco, 350 nm, in mm (di serie 0.45)
  G4bool fRastrWLS;          // true (di serie): la rastrematura e' dello stesso acrilico WLS della lastra
  G4String fPosizione;       // "foro" (di serie dal 4/12 sera): lastra centrata sull'asse del foro del PMT, rastrematura
                             // dritta; "parete": lastra sulla parete corta, rastrematura che piega verso il foro;
                             // "fondo": lastra orizzontale sul fondo, curva in su alle estremita', poi la rastrematura
  G4bool fRiflettente;       // true: bordi della lastra (fondo e fianchi) e fianchi della rastrematura rivestiti di uno
                             // specchio con un velo d'aria (di serie false)
  G4double fRiflBordi;       // riflettivita' dello specchio (di serie 0.90, alluminio)
  G4String fMateriale;       // materiale WLS della lastra: acrilico (bis-MSB, di serie), bc480, bc484 (PVT di Luxium)
  G4double fRaggioCurva;     // posizione "fondo": raggio interno della curva fra lastra orizzontale e tratto verticale, mm (40)
  G4double fStrisce;         // > 0: guida a fettine, larghezza del bordo alto coperta dalle strisce in mm (fascia-fotocatodo)
  G4double fScintLastra;     // scintillazione della lastra di PVT (e delle fettine), fotoni/MeV (0 = spenta)
  G4double fRaggioFettine;   // raggio delle curve delle fettine in mm (0 = max(10 mm, 3 t))
  G4double fLargFettina;     // larghezza delle fettine in mm (18 di serie = una colonna; 9 = due colonne)
  G4String fGuida;           // rastrematura (di serie) | fascia (fascia-fotocatodo ideale) | fettine (costruite, PMT 18x18)
                             // | pila (strisce da 18 mm impilate, senza torsione, PMT 18x18; 2026-12-10)
  // Qualita' delle superfici della guida (2026-12-10, bilancio della guida; di serie tutto come prima)
  G4double fRugosita;        // sigma_alpha in gradi delle facce nude verso l'acqua (lastra, curva; fettine e rastrematura
                             // se non riflettenti), 0 = lisce come prima
  G4double fRugositaFettine; // sigma_alpha in gradi delle facce delle fettine avvolte nello specchio (0 = lisce)
  G4double fPerditaRifl;     // probabilita' di perdere il fotone a ogni urto sulle facce nude verso l'acqua (0 = niente)
  G4String fVeloSpecchio;    // "aria" (di serie, come prima) | "acqua": cosa c'e' fra la plastica e lo specchio
  // Guida a pila (/wc/lastra/guida pila, 2026-12-10)
  G4double fAltSPila;        // altezza della S nello spessore in mm (di serie 28)
  G4String fVentaglioPila;   // "sopraS" (di serie: ventaglio dopo la S) | "tutto" (ventaglio su tutta l'altezza, strati alternati)
  // Incarto delle strisce (fettine o pila; 2026-12-10)
  G4String fIncartoStrisce;  // "specchio" (di serie, come prima: speculare, R = /wc/lastra/riflettivita) | "teflon" (diffusore)
  G4double fRiflTeflon;      // riflettivita' dell'incarto di Teflon (di serie 0.97)
  G4GenericMessenger* fMessLastra;
};

#endif
