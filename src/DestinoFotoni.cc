// Destino dei fotoni nella guida di luce di single_estremita: vedi DestinoFotoni.hh (2026-12-10).
#include "DestinoFotoni.hh"

#include "G4AnalysisManager.hh"
#include "G4Event.hh"
#include "G4EventManager.hh"
#include "G4GenericMessenger.hh"
#include "G4LogicalBorderSurface.hh"
#include "G4OpticalSurface.hh"
#include "G4LogicalVolume.hh"
#include "G4LogicalVolumeStore.hh"
#include "G4Material.hh"
#include "G4OpBoundaryProcess.hh"
#include "G4OpticalPhoton.hh"
#include "G4PhysicalConstants.hh"
#include "G4PhysicalVolumeStore.hh"
#include "G4ProcessManager.hh"
#include "G4Step.hh"
#include "G4SystemOfUnits.hh"
#include "G4Track.hh"
#include "G4VPhysicalVolume.hh"
#include "G4VProcess.hh"

#include <cmath>
#include <cstdlib>
#include <unordered_map>
#include <unordered_set>

namespace {
G4bool gAttivo = false;
G4GenericMessenger* gMess = nullptr;
G4ThreadLocal G4int gNtupla = -1;
// dalla costruzione (thread principale), poi solo letti
std::vector<G4double> gZTors;
G4double gYc = 0.;

struct InfoVol { G4int tratto; G4int fettina; };
G4ThreadLocal std::unordered_map<const G4VPhysicalVolume*, InfoVol>* gVol = nullptr;
G4ThreadLocal std::unordered_set<const G4LogicalVolume*>* gLvPlastica = nullptr;
G4ThreadLocal std::unordered_set<const G4LogicalVolume*>* gLvPMT = nullptr;

struct Stato {
  G4int maschera = 0, fettina = -1, trNascita = 9, trUscita = -1;
  G4ThreeVector pUscita;
  G4bool fatto = false;
};
G4ThreadLocal std::unordered_map<G4int, Stato>* gStato = nullptr;

// volumi fisici -> tratto (e indice della fettina), e volumi logici della plastica della guida e dei PMT
void Prepara() {
  gVol = new std::unordered_map<const G4VPhysicalVolume*, InfoVol>();
  gLvPlastica = new std::unordered_set<const G4LogicalVolume*>();
  gLvPMT = new std::unordered_set<const G4LogicalVolume*>();
  for (const G4LogicalVolume* lv : *G4LogicalVolumeStore::GetInstance()) {
    if (lv->GetMaterial() && lv->GetMaterial()->GetName().rfind("WC_Lastra", 0) == 0) gLvPlastica->insert(lv);
    if (lv->GetName().rfind("LogicPMT", 0) == 0) gLvPMT->insert(lv);
  }
  for (const G4VPhysicalVolume* pv : *G4PhysicalVolumeStore::GetInstance()) {
    const G4String& n = pv->GetName();
    InfoVol iv{9, -1};
    if (n == "WaterPhys") iv.tratto = 0;
    else if (n == "Lastra_Fondo") iv.tratto = 1;
    else if (n.rfind("Lastra_Curva_", 0) == 0) iv.tratto = 2;
    else if (n == "Lastra_R" || n == "Lastra_L" || n.rfind("Rastrematura_", 0) == 0) iv.tratto = 3;
    else if (n.rfind("Lastra_Fetta_", 0) == 0) { iv.tratto = 4; iv.fettina = std::atoi(n.c_str() + 13); }
    else if (n.rfind("Bacchetta_", 0) == 0) iv.tratto = 7;
    else if (n.rfind("Grasso_", 0) == 0 || n.rfind("PhysPMT_", 0) == 0) iv.tratto = 8;
    else continue;
    (*gVol)[pv] = iv;
  }
}

InfoVol Info(const G4VPhysicalVolume* pv) {
  if (!pv) return {9, -1};
  const auto it = gVol->find(pv);
  return it == gVol->end() ? InfoVol{9, -1} : it->second;
}

// tratto di un punto in un volume: nelle fettine dipende dalla posizione (torsione, curve e corsie, convergenza)
G4int Tratto(const G4VPhysicalVolume* pv, const G4ThreeVector& p) {
  const InfoVol iv = Info(pv);
  if (iv.tratto != 4 || iv.fettina < 0 || iv.fettina >= (G4int)gZTors.size()) return iv.tratto;
  if (p.z() < gZTors[iv.fettina]) return 4;
  return std::fabs(p.y()) > gYc ? 5 : 6;
}

G4OpBoundaryProcessStatus StatoBordo() {
  static G4ThreadLocal G4OpBoundaryProcess* bordo = nullptr;
  if (!bordo) {
    G4ProcessVector* pv = G4OpticalPhoton::Definition()->GetProcessManager()->GetPostStepProcessVector();
    for (G4int j = 0; j < (G4int)pv->entries(); ++j)
      if ((*pv)[j]->GetProcessName() == "OpBoundary") { bordo = dynamic_cast<G4OpBoundaryProcess*>((*pv)[j]); break; }
  }
  return bordo ? bordo->GetStatus() : Undefined;
}

// bordo con uno specchio dietro (backpainted): il fotone non lo attraversa mai, anche quando lo stato e' FresnelRefraction
// (rifratto nel velo, riflesso dallo specchio e rifratto di nuovo nella plastica)
G4bool BordoDipinto(const G4VPhysicalVolume* a, const G4VPhysicalVolume* b) {
  const G4LogicalBorderSurface* s = G4LogicalBorderSurface::GetSurface(a, b);
  if (!s) return false;
  const auto* os = dynamic_cast<const G4OpticalSurface*>(s->GetSurfaceProperty());
  return os && (os->GetFinish() == polishedbackpainted || os->GetFinish() == groundbackpainted);
}

void Scrivi(const G4Track* tr, const Stato& s, G4int esito, G4int trFine, const G4ThreeVector& pf) {
  auto am = G4AnalysisManager::Instance();
  const G4int n = gNtupla;
  const G4VProcess* cr = tr->GetCreatorProcess();
  const G4String crn = cr ? cr->GetProcessName() : G4String("");
  const G4int nascita = tr->GetParentID() == 0 ? 0 : crn == "OpWLS" ? 1 : crn == "Cerenkov" ? 2
                      : crn == "Scintillation" ? 3 : 4;
  const G4ThreeVector& v = tr->GetVertexPosition();
  am->FillNtupleIColumn(n, 0, G4EventManager::GetEventManager()->GetConstCurrentEvent()->GetEventID());
  am->FillNtupleIColumn(n, 1, tr->GetTrackID());
  am->FillNtupleIColumn(n, 2, tr->GetParentID());
  am->FillNtupleIColumn(n, 3, nascita);
  am->FillNtupleIColumn(n, 4, s.trNascita);
  am->FillNtupleDColumn(n, 5, v.x() / mm);
  am->FillNtupleDColumn(n, 6, v.y() / mm);
  am->FillNtupleDColumn(n, 7, v.z() / mm);
  am->FillNtupleDColumn(n, 8, h_Planck * c_light / tr->GetVertexKineticEnergy() / nm);
  am->FillNtupleIColumn(n, 9, esito);
  am->FillNtupleIColumn(n, 10, trFine);
  am->FillNtupleDColumn(n, 11, pf.x() / mm);
  am->FillNtupleDColumn(n, 12, pf.y() / mm);
  am->FillNtupleDColumn(n, 13, pf.z() / mm);
  am->FillNtupleIColumn(n, 14, s.maschera);
  am->FillNtupleIColumn(n, 15, s.fettina);
  am->FillNtupleIColumn(n, 16, s.trUscita);
  am->FillNtupleDColumn(n, 17, s.pUscita.x() / mm);
  am->FillNtupleDColumn(n, 18, s.pUscita.y() / mm);
  am->FillNtupleDColumn(n, 19, s.pUscita.z() / mm);
  am->FillNtupleDColumn(n, 20, tr->GetTrackLength() / mm);
  am->AddNtupleRow(n);
}
}  // namespace

void DestinoFotoni::CreaComandi() {
  if (gMess) return;
  gMess = new G4GenericMessenger(&gAttivo, "/wc/output/", "uscita");
  gMess->DeclareProperty("destinoFotoni", gAttivo,
      "true: ntupla \"Destino\", una riga per ogni fotone nato nella plastica della guida di single_estremita (lastra, "
      "curva, fettine, blocchetto): dove nasce, come e dove finisce, tratti attraversati, prima uscita nell'acqua "
      "(DestinoFotoni.hh). Di serie false. Non cambia la fisica.");
}

G4bool DestinoFotoni::Attivo() { return gAttivo; }

void DestinoFotoni::RegistraFettine(const std::vector<G4double>& zFineTorsione, G4double yc) {
  gZTors = zFineTorsione;
  gYc = yc;
}

void DestinoFotoni::CreaNtupla() {
  if (!gAttivo || gNtupla >= 0) return;
  auto am = G4AnalysisManager::Instance();
  gNtupla = am->CreateNtuple("Destino", "Destino dei fotoni nati nella guida (DestinoFotoni.hh)");
  am->CreateNtupleIColumn("EventID");          // 0
  am->CreateNtupleIColumn("TrackID");          // 1
  am->CreateNtupleIColumn("ParentID");         // 2
  am->CreateNtupleIColumn("Nascita");          // 3  0 primario, 1 WLS, 2 Cherenkov, 3 scintillazione, 4 altro
  am->CreateNtupleIColumn("Tratto_nascita");   // 4
  am->CreateNtupleDColumn("X0_mm");            // 5
  am->CreateNtupleDColumn("Y0_mm");            // 6
  am->CreateNtupleDColumn("Z0_mm");            // 7
  am->CreateNtupleDColumn("Lambda0_nm");       // 8
  am->CreateNtupleIColumn("Esito");            // 9  0 PMT, 1 plastica, 2 WLS, 3 superficie (plastica), 4 acqua,
                                               //    5 rivestimento, 6 specchio dall'acqua, 7 altro
  am->CreateNtupleIColumn("Tratto_fine");      // 10
  am->CreateNtupleDColumn("Xf_mm");            // 11
  am->CreateNtupleDColumn("Yf_mm");            // 12
  am->CreateNtupleDColumn("Zf_mm");            // 13
  am->CreateNtupleIColumn("Tratti_visitati");  // 14 bit k = tratto k
  am->CreateNtupleIColumn("Fettina");          // 15 prima fettina in cui e' entrato, -1 mai
  am->CreateNtupleIColumn("Tratto_uscita");    // 16 prima uscita dalla plastica nell'acqua, -1 mai
  am->CreateNtupleDColumn("Xu_mm");            // 17
  am->CreateNtupleDColumn("Yu_mm");            // 18
  am->CreateNtupleDColumn("Zu_mm");            // 19
  am->CreateNtupleDColumn("L_mm");             // 20
  am->FinishNtuple(gNtupla);
}

void DestinoFotoni::InizioEvento() {
  if (!gAttivo || gNtupla < 0) return;
  if (!gVol) { Prepara(); gStato = new std::unordered_map<G4int, Stato>(); }
  gStato->clear();
}

void DestinoFotoni::Passo(const G4Step* step) {
  if (!gStato) return;
  const G4Track* tr = step->GetTrack();
  if (!gLvPlastica->count(tr->GetLogicalVolumeAtVertex())) return;
  Stato& s = (*gStato)[tr->GetTrackID()];
  if (s.fatto) return;
  const G4StepPoint* pre = step->GetPreStepPoint();
  const G4StepPoint* post = step->GetPostStepPoint();
  const G4VPhysicalVolume* pvPre = pre->GetPhysicalVolume();
  const G4VPhysicalVolume* pvPost = post->GetPhysicalVolume();
  const InfoVol ip = Info(pvPre);
  const G4int trPre = Tratto(pvPre, pre->GetPosition()), trPost = Tratto(pvPre, post->GetPosition());
  if (tr->GetCurrentStepNumber() == 1) s.trNascita = trPre;
  s.maschera |= (1 << trPre) | (1 << trPost);
  if (ip.fettina >= 0 && s.fettina < 0) s.fettina = ip.fettina;
  const G4bool inPlastica = ip.tratto >= 1 && ip.tratto <= 7;

  // arrivato al PMT: un passo nel vetro, come per PMTSD (ntupla "Fotoni")
  if (pvPre && gLvPMT->count(pvPre->GetLogicalVolume())) {
    Scrivi(tr, s, 0, 8, pre->GetPosition());
    s.fatto = true;
    return;
  }
  // prima uscita dalla plastica nell'acqua: passo che finisce sul bordo con l'acqua e rifrazione (in un passo sul
  // bordo il volume del punto finale e' quello di la' anche se il fotone viene riflesso)
  if (inPlastica && s.trUscita < 0 && post->GetStepStatus() == fGeomBoundary && pvPost && Info(pvPost).tratto == 0
      && StatoBordo() == FresnelRefraction && !BordoDipinto(pvPre, pvPost)) {
    s.trUscita = trPost;
    s.pUscita = post->GetPosition();
  }
  if (tr->GetTrackStatus() != fStopAndKill) return;
  const G4VProcess* pp = post->GetProcessDefinedStep();
  const G4String proc = pp ? pp->GetProcessName() : G4String("");
  G4int esito = 7;
  if (proc == "OpWLS") esito = 2;
  else if (proc == "OpAbsorption") esito = inPlastica ? 1 : ip.tratto == 0 ? 4 : 7;
  else {
    const G4OpBoundaryProcessStatus st = StatoBordo();
    if (st == Absorption || st == Detection) {
      if (inPlastica) esito = 3;
      else if (ip.tratto == 0) esito = (pvPost && pvPost->GetName() == "TankPhys") ? 5 : 6;
    }
  }
  Scrivi(tr, s, esito, trPost, post->GetPosition());
  s.fatto = true;
}
