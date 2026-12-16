#include "PrimaryGeneratorAction.hh"
#include "EventAction.hh"
#include "G4GeneralParticleSource.hh"
#include "G4EventManager.hh"
#include "G4Event.hh"
#include "G4PrimaryVertex.hh"
#include "G4PrimaryParticle.hh"
#include "G4OpticalPhoton.hh"
#include "Randomize.hh"
#include "G4PhysicalConstants.hh"

PrimaryGeneratorAction::PrimaryGeneratorAction()
: G4VUserPrimaryGeneratorAction(), fGPS(nullptr)
{
  fGPS = new G4GeneralParticleSource();
}

PrimaryGeneratorAction::~PrimaryGeneratorAction() { delete fGPS; }

void PrimaryGeneratorAction::GeneratePrimaries(G4Event* anEvent)
{
  // Determina il tipo di sorgente dalla particella corrente del GPS
  // e lo passa all'EventAction PRIMA di generare il vertice,
  // così è disponibile per tutta la durata dell'evento.
  G4int srcType = 0; // default: e-
  auto* src = fGPS->GetCurrentSource();
  if (src && src->GetParticleDefinition()) {
    G4String pname = src->GetParticleDefinition()->GetParticleName();
    if      (pname == "e-"  || pname == "e+")           srcType = 0;
    else if (pname == "gamma")                           srcType = 1;
    else if (pname == "mu-" || pname == "mu+")           srcType = 2;
    else if (pname == "opticalphoton")                   srcType = 3;
    else if (pname == "neutron")                         srcType = 4;   // passo B, 2026-12-16
  }

  auto* ea = static_cast<EventAction*>(
      G4EventManager::GetEventManager()->GetUserEventAction());
  if (ea) ea->SetSourceType(srcType);

  fGPS->GeneratePrimaryVertex(anEvent);

  // Fotoni ottici primari (gun_fotoni_*.mac, 2026-12-10): il GPS li lascia senza polarizzazione; se ne da' una casuale,
  // perpendicolare alla direzione. Solo per i fotoni ottici: le altre sorgenti non usano numeri casuali in piu'.
  for (G4int iv = 0; iv < anEvent->GetNumberOfPrimaryVertex(); ++iv)
    for (G4PrimaryParticle* pp = anEvent->GetPrimaryVertex(iv)->GetPrimary(); pp; pp = pp->GetNext()) {
      if (pp->GetG4code() != G4OpticalPhoton::Definition() || pp->GetPolarization().mag2() > 0.5) continue;
      const G4ThreeVector d = pp->GetMomentumDirection();
      const G4ThreeVector e1 = d.orthogonal().unit(), e2 = d.cross(e1);
      const G4double phi = twopi * G4UniformRand();
      pp->SetPolarization(std::cos(phi) * e1 + std::sin(phi) * e2);
    }
}
