#include "PhysicsList.hh"
#include "G4EmStandardPhysics.hh"
#include "G4EmExtraPhysics.hh"
#include "G4OpticalPhysics.hh"
#include "G4DecayPhysics.hh"
#include "G4OpticalParameters.hh"
#include "G4GenericMessenger.hh"
#include "G4HadronElasticPhysicsHP.hh"
#include "G4HadronPhysicsQGSP_BIC_HP.hh"
#include "G4StoppingPhysics.hh"
#include "G4IonPhysics.hh"
#include "G4ThermalNeutrons.hh"
#include "G4StateManager.hh"
#include "G4ios.hh"

PhysicsList::PhysicsList(): G4VModularPhysicsList() {
  RegisterPhysics(new G4EmStandardPhysics());
  RegisterPhysics(new G4EmExtraPhysics());  // muon-nuclear + gamma-nuclear
  RegisterPhysics(new G4DecayPhysics());

  G4OpticalPhysics* opticalPhysics = new G4OpticalPhysics();
  RegisterPhysics(opticalPhysics);

  G4OpticalParameters* params = G4OpticalParameters::Instance();
  params->SetProcessActivation("Cerenkov",      true);
  // Accesa dal 2026-10-29: scintilla il nucleo delle fibre del WC
  // (FiberScintillation.hh) e, solo con /wc/panel/optics true, l'EJ-200 dei
  // pannelli: gli unici materiali con le proprieta' di scintillazione.
  // /wc/fiber/scintYield 0 riporta il WC al comportamento di prima.
  params->SetProcessActivation("Scintillation", true);
  params->SetProcessActivation("OpAbsorption",  true);
  params->SetProcessActivation("OpRayleigh",    true);
  params->SetProcessActivation("OpBoundary",    true);
  params->SetProcessActivation("OpWLS",         true);
  // Riemissione del WLS con decadimento esponenziale (WLSTIMECONSTANT: 2.41 ns
  // nelle fibre del WC, 12 ns in quelle dei pannelli). Il default di Geant4
  // 11.4 e' "delta": fino al 2026-11-03 ogni fotone usciva dopo esattamente la
  // costante di tempo, un ritardo fisso senza coda.
  params->SetWLSTimeProfile("exponential");
  params->SetVerboseLevel(1);

  fMessenger = new G4GenericMessenger(this, "/wc/physics/", "fisica");
  fMessenger->DeclareMethod("neutroni", &PhysicsList::AttivaNeutroni,
      "true: aggiunge la fisica adronica di QGSP_BIC_HP coi neutroni lenti (G4NDL) e lo scattering termico. "
      "PRIMA di /run/initialize. Di serie spenta.")
      .SetStates(G4State_PreInit);
}

PhysicsList::~PhysicsList() { delete fMessenger; }

// Passo B (2026-12-16). I costruttori sono quelli di QGSP_BIC_HP (Geant4 11.4), aggiunti in coda a quelli di sempre;
// le particelle che servono (mesoni, barioni, ioni) le crea gia' G4DecayPhysics. Niente G4NeutronTrackingCut: i
// neutroni termici vivono centinaia di microsecondi prima della cattura. Niente decadimento radioattivo: i nuclei
// prodotti (28Al, 56Mn, ...) restano fermi.
void PhysicsList::AttivaNeutroni(G4bool attiva) {
  if (!attiva || fNeutroni) return;
  fNeutroni = true;
  RegisterPhysics(new G4HadronElasticPhysicsHP());
  RegisterPhysics(new G4HadronPhysicsQGSP_BIC_HP());
  RegisterPhysics(new G4StoppingPhysics());
  RegisterPhysics(new G4IonPhysics());
  RegisterPhysics(new G4ThermalNeutrons());
  G4cout << "[fisica] neutroni ACCESI: elastica HP, QGSP_BIC_HP, stopping, ioni, scattering termico" << G4endl;
}
