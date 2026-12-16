#include "SteppingAction.hh"
#include "EventAction.hh"
#include "FiberScintillation.hh"
#include "ScintPanel.hh"
#include "G4Step.hh"
#include "G4Event.hh"
#include "G4EventManager.hh"
#include "G4SystemOfUnits.hh"
#include "G4OpticalPhoton.hh"
#include "G4OpBoundaryProcess.hh"
#include "G4ProcessManager.hh"
#include "G4AnalysisManager.hh"
#include "G4VProcess.hh"
#include "G4VPhysicalVolume.hh"
#include "G4LogicalVolume.hh"
#include "G4Material.hh"
#include "OrigineFotone.hh"
#include "CatenaOttica.hh"
#include "DestinoFotoni.hh"
#include "UscitaNeutroni.hh"

namespace {
// Il volume di un punto del passo per la catena (OrigineCatena::Volume)
G4int CodiceVolume(const G4StepPoint* p) {
  const G4VPhysicalVolume* pv = p->GetPhysicalVolume();
  if (!pv) return OrigineCatena::AltroVolume;
  const G4String& nome = pv->GetName();
  if (nome == "WaterPhys") return OrigineCatena::Acqua;
  if (ScintPanel::Get().PanelIndex(p->GetTouchable()) >= 0) return OrigineCatena::Pannelli;
  if (nome == "core") return OrigineCatena::NucleoFibra;
  if (nome == "TankPhys") return OrigineCatena::Serbatoio;
  const G4String& mat = pv->GetLogicalVolume()->GetMaterial()->GetName();
  if (mat == "G4_PLEXIGLASS") return OrigineCatena::RivestimentoFibra;
  if (mat.rfind("WC_Lastra", 0) == 0) return OrigineCatena::Lastra;
  if (mat == "G4_POLYETHYLENE") return OrigineCatena::SupportiHDPE;
  if (mat == "G4_GLASS_PLATE") return OrigineCatena::PMT;
  if (mat == "G4_AIR") return OrigineCatena::Aria;
  return OrigineCatena::AltroVolume;
}

G4int CodiceProcesso(const G4VProcess* p) {
  if (!p) return OrigineCatena::AltroNeutro;
  const G4String& n = p->GetProcessName();
  if (n == "compt") return OrigineCatena::Compton;
  if (n == "phot") return OrigineCatena::Fotoelettrico;
  if (n == "conv") return OrigineCatena::Coppia;
  return OrigineCatena::AltroNeutro;
}

// L'etichetta d'origine dei fotoni ottici nati in questo passo (OrigineFotone.hh,
// /wc/output/photonOrigin). Scintillazione e Cherenkov dal volume del passo;
// i fotoni del WLS la copiano dal fotone assorbito, che e' la traccia del passo.
// Dal 2026-11-18 anche la catena (OrigineCatena): le particelle cariche nate
// in questo passo la ricevono (da un neutro: volume e processo di questo
// passo; da una carica: quella della madre), i fotoni di scintillazione e
// Cherenkov prendono quella della traccia che li emette.
void EtichettaFotoni(const G4Step* step) {
  const auto* nati = step->GetSecondaryInCurrentStep();
  if (!nati || nati->empty()) return;
  const G4StepPoint* pre = step->GetPreStepPoint();
  const G4VPhysicalVolume* pv = pre->GetPhysicalVolume();
  const G4String nome = pv ? pv->GetName() : G4String("");
  const G4Track* madre = step->GetTrack();
  const auto* catena = dynamic_cast<const OrigineCatena*>(madre->GetUserInformation());
  const G4bool madreCarica = madre->GetDefinition()->GetPDGCharge() != 0.;
  G4int volPasso = -2;                       // calcolato solo se serve
  auto volumePasso = [&]() { if (volPasso == -2) volPasso = CodiceVolume(pre); return volPasso; };
  for (const G4Track* s : *nati) {
    if (s->GetUserInformation()) continue;
    if (s->GetDefinition() != G4OpticalPhoton::Definition()) {
      // la catena delle particelle cariche; i neutri (gamma di frenamento, ...)
      // non la portano: le cariche che producono aprono una catena nuova
      if (s->GetDefinition()->GetPDGCharge() == 0.) continue;
      OrigineCatena* c = !madreCarica ? new OrigineCatena(volumePasso(), CodiceProcesso(s->GetCreatorProcess()))
                       : catena      ? new OrigineCatena(catena->Volume(), catena->Processo())
                                     : new OrigineCatena(volumePasso(), OrigineCatena::DalPrimarioCarico);
      const_cast<G4Track*>(s)->SetUserInformation(c);
      continue;
    }
    const G4VProcess* cp = s->GetCreatorProcess();
    if (!cp) continue;
    const G4String& proc = cp->GetProcessName();
    // catena della traccia che emette (senza catena: e' il primario carico)
    const G4int vC = catena ? catena->Volume() : volumePasso();
    const G4int pC = catena ? catena->Processo() : G4int(OrigineCatena::Primario);
    OrigineFotone* info = nullptr;
    if (proc == "Scintillation") {
      const G4bool lastraS = nome.rfind("Lastra_", 0) == 0;   // lastra e fettine di single_estremita
      info = (nome == "core") ? new OrigineFotone(OrigineFotone::ScintFibra, s->GetGlobalTime() - pre->GetGlobalTime(), vC, pC)
           : lastraS ? new OrigineFotone(OrigineFotone::ScintLastra, s->GetGlobalTime() - pre->GetGlobalTime(), vC, pC)
                     : new OrigineFotone(OrigineFotone::Altro, 0., vC, pC);
    } else if (proc == "Cerenkov") {
      const G4bool lastra = nome.rfind("Lastra_", 0) == 0 || nome.rfind("Rastrematura_", 0) == 0 ||
                            nome.rfind("Bacchetta_", 0) == 0;   // single_estremita
      const G4int o = (nome == "WaterPhys") ? OrigineFotone::CherenkovAcqua
                    : (nome == "core") ? OrigineFotone::CherenkovFibra
                    : lastra ? OrigineFotone::CherenkovLastra : OrigineFotone::Altro;
      info = new OrigineFotone(o, 0., vC, pC);
    } else if (proc == "OpWLS") {
      const auto* m = dynamic_cast<const OrigineFotone*>(madre->GetUserInformation());
      if (m) info = new OrigineFotone(m->Origine(), m->Ritardo(), m->VolCatena(), m->ProcCatena());
    }
    if (info) const_cast<G4Track*>(s)->SetUserInformation(info);   // la traccia ne diventa proprietaria
  }
}

// Origine, ritardo e catena di un fotone per l'ntupla "Fotoni" (-1, 0, -1, -1 se non c'e' l'etichetta)
void RiempiOrigine(const G4Track* track) {
  G4int o = OrigineFotone::Ignota, v = -1, p = -1;
  G4double r = 0.;
  if (const auto* info = dynamic_cast<const OrigineFotone*>(track->GetUserInformation())) {
    o = info->Origine();
    r = info->Ritardo();
    v = info->VolCatena();
    p = info->ProcCatena();
  }
  auto am = G4AnalysisManager::Instance();
  am->FillNtupleIColumn(1, 6, o);
  am->FillNtupleDColumn(1, 7, r / ns);
  am->FillNtupleIColumn(1, 8, v);
  am->FillNtupleIColumn(1, 9, p);
}

// Esito del processo di bordo nel passo appena fatto (il processo e' uno per thread)
G4OpBoundaryProcessStatus StatoBordo() {
  static G4ThreadLocal G4OpBoundaryProcess* bordo = nullptr;
  if (!bordo) {
    G4ProcessVector* pv = G4OpticalPhoton::Definition()->GetProcessManager()->GetPostStepProcessVector();
    for (G4int j = 0; j < (G4int)pv->entries(); ++j)
      if ((*pv)[j]->GetProcessName() == "OpBoundary") {
        bordo = dynamic_cast<G4OpBoundaryProcess*>((*pv)[j]);
        break;
      }
  }
  return bordo ? bordo->GetStatus() : Undefined;
}
}

SteppingAction::SteppingAction() : G4UserSteppingAction() {}
SteppingAction::~SteppingAction() {}

void SteppingAction::UserSteppingAction(const G4Step* step) {

  auto track = step->GetTrack();
  auto eventAction = static_cast<EventAction*>(
      G4EventManager::GetEventManager()->GetUserEventAction());

  // 0. etichetta d'origine dei fotoni ottici nati in questo passo (di serie spenta)
  if (OrigineFotone::Attiva()) EtichettaFotoni(step);

  // ===================================================
  // 1. FOTONI OTTICI: conteggio entrata nelle fibre
  // ===================================================
  if (track->GetDefinition() == G4OpticalPhoton::Definition()) {
    if (CatenaOttica::Attiva()) CatenaOttica::Passo(step);   // (2026-11-26, di serie spenta)
    if (DestinoFotoni::Attivo()) DestinoFotoni::Passo(step); // (2026-12-10, di serie spento)
    auto prePoint  = step->GetPreStepPoint();
    auto postPoint = step->GetPostStepPoint();
    if (prePoint->GetPhysicalVolume() && postPoint->GetPhysicalVolume()) {
      G4String preName  = prePoint->GetPhysicalVolume()->GetName();
      G4String postName = postPoint->GetPhysicalVolume()->GetName();
      // (single_estremita: l'ingresso nelle lastre WLS e nelle rastremature conta come l'ingresso nelle fibre)
      bool isFiber = (postName.find("P_")    != std::string::npos ||
                      postName.find("Fib")   != std::string::npos ||
                      postName.find("Fiber") != std::string::npos ||
                      postName.rfind("Lastra_", 0) == 0 || postName.rfind("Rastrematura_", 0) == 0);
      if (preName == "WaterPhys" && isFiber) {
        if (track->GetCreatorProcess() &&
            track->GetCreatorProcess()->GetProcessName() == "Cerenkov") {
          if (eventAction->IsPhotonUnique(track->GetTrackID()))
            eventAction->AddCerenkovEntrati();
        }
      }

      // Pannelli (single_pan3), come nel MC della collega:
      //  - un fotone che entra nel nucleo di una fibra (PhotonsInFiber);
      //  - un fotone che arriva al SiPM, dopo grasso e finestra: arrivato
      //    sempre, rivelato se il processo di bordo da' Detection (la PDE e'
      //    l'EFFICIENCY della superficie del SiPM).
      const ScintPanel& pan = ScintPanel::Get();
      if (pan.SiPM() && postPoint->GetStepStatus() == fGeomBoundary) {
        const G4LogicalVolume* preLV  = prePoint->GetPhysicalVolume()->GetLogicalVolume();
        const G4LogicalVolume* postLV = postPoint->GetPhysicalVolume()->GetLogicalVolume();
        if (postLV->GetMaterial() == pan.FiberCore() && preLV->GetMaterial() != pan.FiberCore()) {
          if (eventAction->IsPanelPhotonUnique(track->GetTrackID()))
            eventAction->AddPhotonInFiber(pan.PanelIndex(postPoint->GetTouchable()));
        } else if (postLV == pan.SiPM() && preLV != pan.SiPM()) {
          const G4int k = pan.PanelIndex(postPoint->GetTouchable());
          const G4bool rivelato = (StatoBordo() == Detection);
          const G4double t = postPoint->GetGlobalTime();
          eventAction->AddSiPMPhoton(k, rivelato, t);
          auto am = G4AnalysisManager::Instance();
          am->FillNtupleIColumn(1, 0, G4EventManager::GetEventManager()->GetConstCurrentEvent()->GetEventID());
          am->FillNtupleIColumn(1, 1, track->GetTrackID());
          am->FillNtupleDColumn(1, 2, track->GetKineticEnergy()/eV);
          am->FillNtupleDColumn(1, 3, t/ns);
          am->FillNtupleIColumn(1, 4, 6 + k);
          am->FillNtupleIColumn(1, 5, rivelato ? 1 : 0);
          RiempiOrigine(track);
          am->AddNtupleRow(1);
          track->SetTrackStatus(fStopAndKill);   // gia' assorbito dalla superficie
        }
      }
    }
    return;
  }

  // 1a. depositi nel tempo e catture di neutroni (UscitaNeutroni.hh, 2026-12-16, di serie spenta)
  if (UscitaNeutroni::Attiva()) UscitaNeutroni::Passo(step);

  // ===================================================
  // 1b. ENERGIA NEL NUCLEO DELLE FIBRE (dove scintillano), divisa fra il
  //     tratto dritto e le due estremita' oltre il pettine (curve, fascio):
  //     dice dove nasce la luce di scintillazione
  // ===================================================
  G4double edepFib = step->GetTotalEnergyDeposit();
  if (edepFib > 0) {
    auto pvFib = step->GetPreStepPoint()->GetPhysicalVolume();
    if (pvFib && pvFib->GetName() == "core") {
      G4double x  = step->GetPreStepPoint()->GetPosition().x();
      G4double xe = FiberScintillation::Get().EndX();
      eventAction->AddEdepFiber(x < -xe ? 0 : (x > xe ? 2 : 1), edepFib);
    }
    // 1c. energia nello scintillatore dei pannelli (geometria single_pan3),
    //     con il punto di mezzo del passo nel sistema dello scintillatore
    if (pvFib && pvFib->GetName() == "Pan_ScintPhys") {
      const G4StepPoint* pre = step->GetPreStepPoint();
      const G4ThreeVector centro = 0.5*(pre->GetPosition() + step->GetPostStepPoint()->GetPosition());
      const G4ThreeVector locale = pre->GetTouchable()->GetHistory()->GetTopTransform().TransformPoint(centro);
      eventAction->AddEdepPanel(ScintPanel::Get().PanelIndex(pre->GetTouchable()), edepFib, locale);
    }
  }

  // ===================================================
  // 2. PARTICELLA PRIMARIA NELL'ACQUA (qualsiasi tipo)
  //    trackID==1: e- per testbeam, gamma per fondo, mu- per cosmici
  // ===================================================
  if (track->GetTrackID() == 1) {
    auto volume = track->GetVolume();
    if (volume && volume->GetName() == "WaterPhys") {
      if (step->IsFirstStepInVolume())
        eventAction->SetInitialEnergy(step->GetPreStepPoint()->GetKineticEnergy());
      eventAction->AddEdep(step->GetTotalEnergyDeposit());
      eventAction->AddTrackLength(step->GetStepLength());
    }
    // percorso del primario nello scintillatore di ogni pannello
    else if (volume && volume->GetName() == "Pan_ScintPhys")
      eventAction->AddTrackLPanel(ScintPanel::Get().PanelIndex(step->GetPreStepPoint()->GetTouchable()),
                                  step->GetStepLength());
  }

  // ===================================================
  // 3. PRODUZIONE CHERENKOV (da qualsiasi particella carica) e, nei
  //    pannelli, SCINTILLAZIONE
  // ===================================================
  auto secondaries = step->GetSecondaryInCurrentStep();
  G4int pannello = -2;   // -2: non ancora guardato
  for (auto sec : *secondaries) {
    if (!sec->GetCreatorProcess()) continue;
    const G4String& creatore = sec->GetCreatorProcess()->GetProcessName();
    if (creatore == "Scintillation") {
      // N_Scint dei pannelli; la scintillazione delle fibre del WC no
      if (pannello == -2) pannello = ScintPanel::Get().PanelIndex(step->GetPreStepPoint()->GetTouchable());
      if (pannello >= 0) eventAction->AddScintPanel(pannello);
      continue;
    }
    if (creatore == "Cerenkov") {
      // il Cherenkov dei pannelli (c'e' solo con /wc/panel/optics true) non
      // e' del WC
      if (pannello == -2) pannello = ScintPanel::Get().PanelIndex(step->GetPreStepPoint()->GetTouchable());
      if (pannello >= 0) continue;
      eventAction->AddCerenkovProd();
      G4bool isPrimary = (track->GetTrackID() == 1);
      G4String parentProc = (track->GetCreatorProcess()) ?
                             track->GetCreatorProcess()->GetProcessName() : "";
      eventAction->AddCerenkovByProcess(parentProc, isPrimary);
    }
  }
}
