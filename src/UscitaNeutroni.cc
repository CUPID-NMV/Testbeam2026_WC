// Uscita per i neutroni: vedi UscitaNeutroni.hh (passo B, 2026-12-16).
#include "UscitaNeutroni.hh"
#include "ScintPanel.hh"

#include "G4AnalysisManager.hh"
#include "G4Electron.hh"
#include "G4Gamma.hh"
#include "G4GenericMessenger.hh"
#include "G4LossTableManager.hh"
#include "G4Material.hh"
#include "G4MaterialCutsCouple.hh"
#include "G4MuonMinus.hh"
#include "G4MuonPlus.hh"
#include "G4Neutron.hh"
#include "G4ParticleDefinition.hh"
#include "G4Positron.hh"
#include "G4Proton.hh"
#include "G4Step.hh"
#include "G4SystemOfUnits.hh"
#include "G4Track.hh"
#include "G4VPhysicalVolume.hh"
#include "G4VProcess.hh"

#include <algorithm>
#include <vector>

namespace {
G4bool gAttiva = false;
G4double gFinestra = 1000.*ns;
G4double gBirksPan = 0.126;        // mm/MeV, numero puro (il comando non ha unita')
G4GenericMessenger* gMess = nullptr;
G4ThreadLocal G4int gNtDep = -1;
G4ThreadLocal G4int gNtCatt = -1;

struct Passo1 { G4double t, edep, edepNuc, evis, evisNuc; G4ThreeVector p; };
const G4int kNVol = 5;   // 0/1/2 pannelli, 3 acqua, 4 lastre
G4ThreadLocal std::vector<Passo1>* gPassi = nullptr;   // gPassi[v]

struct Cattura { G4double t; G4ThreeVector p; G4int vol, Z, A, ng; G4double eg; };
G4ThreadLocal std::vector<Cattura>* gCatture = nullptr;

// Volume dei depositi: -1 se non interessa
G4int VolumeDeposito(const G4StepPoint* pre) {
  const G4VPhysicalVolume* pv = pre->GetPhysicalVolume();
  if (!pv) return -1;
  const G4String& n = pv->GetName();
  if (n == "Pan_ScintPhys") {
    const G4int k = ScintPanel::Get().PanelIndex(pre->GetTouchable());
    return (k >= 0 && k < 3) ? k : -1;
  }
  if (n == "WaterPhys") return 3;
  if (pv->GetLogicalVolume()->GetMaterial()->GetName().rfind("WC_Lastra", 0) == 0) return 4;
  return -1;
}

// Volume delle catture: quelli dei depositi, piu' 5 resto del pannello, 6 il resto, 7 aria
G4int VolumeCattura(const G4StepPoint* pre) {
  const G4int v = VolumeDeposito(pre);
  if (v >= 0) return v;
  const G4VPhysicalVolume* pv = pre->GetPhysicalVolume();
  if (!pv) return 6;
  if (ScintPanel::Get().PanelIndex(pre->GetTouchable()) >= 0) return 5;
  if (pv->GetLogicalVolume()->GetMaterial()->GetName() == "G4_AIR") return 7;
  return 6;
}

G4bool Leggera(const G4ParticleDefinition* p) {
  return p == G4Electron::Definition() || p == G4Positron::Definition() || p == G4Gamma::Definition() ||
         p == G4MuonMinus::Definition() || p == G4MuonPlus::Definition();
}

// Legge di Birks sul passo, come G4EmSaturation::VisibleEnergyDeposition (Geant4 11.4)
G4double Visibile(const G4Step* step, G4double kB) {
  const G4double edep = step->GetTotalEnergyDeposit();
  if (edep <= 0. || kB <= 0.) return edep;
  const G4ParticleDefinition* p = step->GetTrack()->GetDefinition();
  const G4MaterialCutsCouple* couple = step->GetPreStepPoint()->GetMaterialCutsCouple();
  G4LossTableManager* ltm = G4LossTableManager::Instance();
  if (p == G4Gamma::Definition()) {   // deposito locale di un gamma (rilassamento atomico): come un elettrone
    const G4double r = ltm->GetRange(G4Electron::Electron(), edep, couple);
    return r > 0. ? edep/(1. + kB*edep/r) : edep;
  }
  G4double nloss = std::max(step->GetNonIonizingEnergyDeposit(), 0.);
  G4double eloss = edep - nloss;
  const G4double L = step->GetStepLength();
  if (p->GetPDGCharge() == 0. || eloss < 0. || L <= 0.) { nloss = edep; eloss = 0.; }
  if (eloss > 0.) eloss /= (1. + kB*eloss/L);
  if (nloss > 0.) {
    const G4double r = ltm->GetRange(G4Proton::Proton(), nloss, couple);
    if (r > 0.) nloss /= (1. + kB*nloss/r);
  }
  return eloss + nloss;
}
}  // namespace

void UscitaNeutroni::CreaComandi() {
  if (gMess) return;
  gMess = new G4GenericMessenger(&gAttiva, "/wc/output/", "uscita");
  gMess->DeclareProperty("neutroni", gAttiva,
      "true: ntuple \"Depositi\" (grappoli di energia nel tempo, per volume, con l'energia visibile di Birks) e "
      "\"Catture\" (una riga per neutrone catturato), UscitaNeutroni.hh. Di serie false. Non cambia la fisica.");
  gMess->DeclarePropertyWithUnit("finestraDepositi", "ns", gFinestra,
      "finestra dei grappoli di \"Depositi\": un grappolo prende i passi entro questo tempo dal suo primo (di serie "
      "1000 ns)");
  gMess->DeclareProperty("birksPannelli", gBirksPan,
      "costante di Birks dell'EJ-200 dei pannelli per Evis di \"Depositi\" [mm/MeV] (di serie 0.126). Solo "
      "l'uscita: la scintillazione ottica dei pannelli non cambia.");
}

G4bool UscitaNeutroni::Attiva() { return gAttiva; }

void UscitaNeutroni::CreaNtuple() {
  if (!gAttiva || gNtDep >= 0) return;
  auto am = G4AnalysisManager::Instance();
  gNtDep = am->CreateNtuple("Depositi", "Grappoli di energia per volume (UscitaNeutroni.hh)");
  am->CreateNtupleIColumn("EventID");          // 0
  am->CreateNtupleIColumn("Volume");           // 1  0/1/2 pannello alto/mezzo/basso, 3 acqua, 4 lastre
  am->CreateNtupleDColumn("T_ns");             // 2  primo passo del grappolo
  am->CreateNtupleDColumn("Durata_ns");        // 3
  am->CreateNtupleDColumn("Edep_MeV");         // 4
  am->CreateNtupleDColumn("Edep_nuclei_MeV");  // 5  da protoni, alfa, ioni, pioni, neutroni (non e+-, gamma, mu)
  am->CreateNtupleDColumn("Evis_MeV");         // 6  Birks
  am->CreateNtupleDColumn("Evis_nuclei_MeV");  // 7  la parte di Evis dei nuclei, come sopra
  am->CreateNtupleDColumn("X_mm");             // 8  baricentro dell'energia, sistema del mondo
  am->CreateNtupleDColumn("Y_mm");             // 9
  am->CreateNtupleDColumn("Z_mm");             // 10
  am->FinishNtuple(gNtDep);
  gNtCatt = am->CreateNtuple("Catture", "Neutroni catturati (UscitaNeutroni.hh)");
  am->CreateNtupleIColumn("EventID");          // 0
  am->CreateNtupleDColumn("T_ns");             // 1
  am->CreateNtupleDColumn("X_mm");             // 2
  am->CreateNtupleDColumn("Y_mm");             // 3
  am->CreateNtupleDColumn("Z_mm");             // 4
  am->CreateNtupleIColumn("Volume");           // 5  0-4 come Depositi, 5 resto del pannello, 6 resto, 7 aria
  am->CreateNtupleIColumn("Z_nucleo");         // 6  nucleo prodotto
  am->CreateNtupleIColumn("A_nucleo");         // 7
  am->CreateNtupleIColumn("N_gamma");          // 8
  am->CreateNtupleDColumn("E_gamma_MeV");      // 9
  am->FinishNtuple(gNtCatt);
}

void UscitaNeutroni::InizioEvento() {
  if (!gAttiva || gNtDep < 0) return;
  if (!gPassi) { gPassi = new std::vector<Passo1>[kNVol]; gCatture = new std::vector<Cattura>(); }
  for (G4int v = 0; v < kNVol; v++) gPassi[v].clear();
  gCatture->clear();
}

void UscitaNeutroni::Passo(const G4Step* step) {
  if (!gPassi) return;
  const G4StepPoint* pre = step->GetPreStepPoint();
  const G4StepPoint* post = step->GetPostStepPoint();
  const G4Track* tr = step->GetTrack();

  // cattura di un neutrone
  if (tr->GetDefinition() == G4Neutron::Definition()) {
    const G4VProcess* pr = post->GetProcessDefinedStep();
    if (pr && pr->GetProcessName().rfind("nCapture", 0) == 0) {   // "nCaptureHP" con QGSP_BIC_HP
      Cattura c{post->GetGlobalTime(), post->GetPosition(), VolumeCattura(pre), -1, -1, 0, 0.};
      if (const auto* nati = step->GetSecondaryInCurrentStep()) {
        for (const G4Track* s : *nati) {
          const G4ParticleDefinition* d = s->GetDefinition();
          if (d == G4Gamma::Definition()) { c.ng++; c.eg += s->GetKineticEnergy(); }
          else if (d->GetAtomicNumber() > 0 && d->GetAtomicMass() > 1 && c.Z < 0) {
            c.Z = d->GetAtomicNumber(); c.A = d->GetAtomicMass();
          }
        }
      }
      gCatture->push_back(c);
    }
  }

  // energia nei volumi che interessano
  const G4double edep = step->GetTotalEnergyDeposit();
  if (edep <= 0.) return;
  const G4int v = VolumeDeposito(pre);
  if (v < 0) return;
  G4double evis = edep;
  if (v != 3) {
    G4double kB = pre->GetMaterial()->GetIonisation()->GetBirksConstant();
    if (kB <= 0. && v < 3) kB = gBirksPan*mm/MeV;
    evis = Visibile(step, kB);
  }
  const G4double t = 0.5*(pre->GetGlobalTime() + post->GetGlobalTime());
  const G4ThreeVector p = 0.5*(pre->GetPosition() + post->GetPosition());
  const G4bool leggera = Leggera(tr->GetDefinition());
  gPassi[v].push_back({t, edep, leggera ? 0. : edep, evis, leggera ? 0. : evis, p});
}

void UscitaNeutroni::FineEvento(G4int eventID) {
  if (!gPassi) return;
  auto am = G4AnalysisManager::Instance();
  for (G4int v = 0; v < kNVol; v++) {
    std::vector<Passo1>& ps = gPassi[v];
    if (ps.empty()) continue;
    std::sort(ps.begin(), ps.end(), [](const Passo1& a, const Passo1& b) { return a.t < b.t; });
    std::size_t i = 0;
    while (i < ps.size()) {
      const G4double t0 = ps[i].t;
      G4double e = 0., enuc = 0., ev = 0., en = 0., tl = t0;
      G4ThreeVector b;
      for (; i < ps.size() && ps[i].t < t0 + gFinestra; i++) {
        e += ps[i].edep; enuc += ps[i].edepNuc; ev += ps[i].evis; en += ps[i].evisNuc; b += ps[i].edep*ps[i].p; tl = ps[i].t;
      }
      b /= e;
      G4int c = 0;
      am->FillNtupleIColumn(gNtDep, c++, eventID);
      am->FillNtupleIColumn(gNtDep, c++, v);
      am->FillNtupleDColumn(gNtDep, c++, t0/ns);
      am->FillNtupleDColumn(gNtDep, c++, (tl - t0)/ns);
      am->FillNtupleDColumn(gNtDep, c++, e/MeV);
      am->FillNtupleDColumn(gNtDep, c++, enuc/MeV);
      am->FillNtupleDColumn(gNtDep, c++, ev/MeV);
      am->FillNtupleDColumn(gNtDep, c++, en/MeV);
      am->FillNtupleDColumn(gNtDep, c++, b.x()/mm);
      am->FillNtupleDColumn(gNtDep, c++, b.y()/mm);
      am->FillNtupleDColumn(gNtDep, c++, b.z()/mm);
      am->AddNtupleRow(gNtDep);
    }
  }
  for (const Cattura& k : *gCatture) {
    G4int c = 0;
    am->FillNtupleIColumn(gNtCatt, c++, eventID);
    am->FillNtupleDColumn(gNtCatt, c++, k.t/ns);
    am->FillNtupleDColumn(gNtCatt, c++, k.p.x()/mm);
    am->FillNtupleDColumn(gNtCatt, c++, k.p.y()/mm);
    am->FillNtupleDColumn(gNtCatt, c++, k.p.z()/mm);
    am->FillNtupleIColumn(gNtCatt, c++, k.vol);
    am->FillNtupleIColumn(gNtCatt, c++, k.Z);
    am->FillNtupleIColumn(gNtCatt, c++, k.A);
    am->FillNtupleIColumn(gNtCatt, c++, k.ng);
    am->FillNtupleDColumn(gNtCatt, c++, k.eg/MeV);
    am->AddNtupleRow(gNtCatt);
  }
}
