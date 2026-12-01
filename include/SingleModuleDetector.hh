#ifndef SingleModuleDetector_h
#define SingleModuleDetector_h 1

#include "G4VUserDetectorConstruction.hh"
#include "globals.hh"

class G4VPhysicalVolume;
class G4GenericMessenger;

class SingleModuleDetector : public G4VUserDetectorConstruction
{
public:
  // pannelli = true: sotto il serbatoio i tre pannelli di scintillatore del
  // montaggio al LNGS (geometria "single_pan3", ScintPanel); di serie non ci sono
  SingleModuleDetector(G4bool pannelli = false);
  virtual ~SingleModuleDetector();

  virtual G4VPhysicalVolume* Construct();
  virtual void ConstructSDandField();

private:
  G4bool fPannelli;
  // Ottica del prototipo, da macro PRIMA di /run/initialize (2026-11-25):
  //   /wc/ottica/riflettore teflon | mylar_al   rivestimento interno del serbatoio (di serie teflon, come prima)
  //   /wc/ottica/raccordo true | false          fibre fuori dall'acqua in un tubo di PMMA di 10 cm, incollate,
  //                                             grasso ottico sul PMT (di serie false: foro d'aria di 9 mm, come prima)
  //   /wc/ottica/scalaRiflettivita S            moltiplica la riflettivita' del rivestimento (di serie 1)
  G4String fRiflettore;
  G4bool fRaccordo;
  G4double fScalaR;
  G4double fScalaAbsAcqua;
  G4double fAssClad;         // lunghezza d'assorbimento del cladding delle fibre (0 = di serie, 10 m)   // fattore sulla ABSLENGTH dell'acqua (di serie 1)
  G4GenericMessenger* fMessenger;
};

#endif
