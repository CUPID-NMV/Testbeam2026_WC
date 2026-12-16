#ifndef PhysicsList_h
#define PhysicsList_h 1

#include "G4VModularPhysicsList.hh"

class G4GenericMessenger;

// EM + EmExtra (muon-nucleare, gamma-nucleare) + decadimenti + ottica. Con
//   /wc/physics/neutroni true      (PRIMA di /run/initialize)
// anche la fisica adronica di QGSP_BIC_HP coi neutroni lenti di G4NDL (passo B, ok dell'utente 2026-12-16):
// elastica HP, anelastica QGSP_BIC_HP, cattura e fissione HP sotto 20 MeV, stopping, ioni, e lo scattering termico
// (G4ThermalNeutrons: S(alfa,beta) per G4_WATER e G4_POLYETHYLENE). Di serie spenta: senza il comando la lista e'
// quella di prima, e le produzioni esistenti non cambiano.
class PhysicsList : public G4VModularPhysicsList {
public:
  PhysicsList();
  virtual ~PhysicsList();
  void AttivaNeutroni(G4bool attiva);

private:
  G4bool fNeutroni = false;
  G4GenericMessenger* fMessenger = nullptr;
};

#endif
