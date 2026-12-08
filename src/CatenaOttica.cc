#include "CatenaOttica.hh"
#include "OrigineFotone.hh"

#include "G4Step.hh"
#include "G4Track.hh"
#include "G4VProcess.hh"
#include "G4VPhysicalVolume.hh"
#include "G4LogicalVolume.hh"
#include "G4OpticalPhoton.hh"
#include "G4OpBoundaryProcess.hh"
#include "G4ProcessManager.hh"
#include "G4GenericMessenger.hh"
#include "G4Threading.hh"
#include "G4SystemOfUnits.hh"
#include "G4PhysicalConstants.hh"
#include "G4Exception.hh"

#include <fstream>
#include <cstdlib>
#include "G4ios.hh"
#include <unordered_map>

namespace {
G4String gFile = "";                       // vuoto = spenta
G4GenericMessenger* gMess = nullptr;

// contatori dell'evento
enum C {
  // Cherenkov nell'acqua
  CerNati, CerNatiUV, CerAbsAcqua, CerAbsRivest, CerAbsHDPE, CerWLS, CerAbsCore, CerAbsClad, CerPMT, CerAltro,
  // riemessi dalla WLS (discendenti del Cherenkov nell'acqua)
  WlsNati, WlsPMTCore, WlsPMTClad, WlsAbsCore, WlsAbsClad, WlsReWLS, WlsUscitiAcqua, WlsUscitiAltrove, WlsAltro,
  // lastre WLS di single_estremita (2026-12-04, colonne in fondo): Cherenkov assorbito dal WLS o dalla matrice
  // dell'acrilico; riemessi nell'acrilico arrivati al PMT, e riemessi assorbiti dalla matrice dell'acrilico
  CerWLSLastra, CerAbsLastra, WlsPMTLastra, WlsAbsLastra,
  NC
};
const char* kNomi[NC] = {
  "cer_nati", "cer_nati_uv400", "cer_abs_acqua", "cer_abs_rivestimento", "cer_abs_hdpe", "cer_wls", "cer_abs_core",
  "cer_abs_clad", "cer_pmt", "cer_altro",
  "wls_nati", "wls_pmt_core", "wls_pmt_clad", "wls_abs_core", "wls_abs_clad", "wls_riassorbiti", "wls_morti_acqua",
  "wls_morti_altrove", "wls_altro",
  "cer_wls_lastra", "cer_abs_lastra", "wls_pmt_lastra", "wls_abs_lastra"};

G4ThreadLocal long* gCont = nullptr;
G4ThreadLocal std::unordered_map<G4int, G4double>* gClad = nullptr;   // percorso nel cladding per traccia WLS
G4ThreadLocal std::ofstream* gOut = nullptr;
G4ThreadLocal G4bool gAvvisato = false;

G4bool InCladding(const G4VPhysicalVolume* pv) {
  return pv && pv->GetLogicalVolume()->GetName().find("_CladLog") != std::string::npos;
}
G4bool InCore(const G4VPhysicalVolume* pv) { return pv && pv->GetName() == "core"; }
G4bool InPMT(const G4VPhysicalVolume* pv) {
  return pv && pv->GetLogicalVolume()->GetName().rfind("LogicPMT", 0) == 0;
}
G4bool InAcqua(const G4VPhysicalVolume* pv) { return pv && pv->GetName() == "WaterPhys"; }
G4bool InLastra(const G4VPhysicalVolume* pv) {   // lastre, rastremature e bacchette di single_estremita
  return pv && pv->GetLogicalVolume()->GetMaterial()->GetName().rfind("WC_Lastra", 0) == 0;
}
G4bool InHDPE(const G4VPhysicalVolume* pv) {
  return pv && pv->GetLogicalVolume()->GetMaterial()->GetName() == "G4_POLYETHYLENE";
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
}  // namespace

void CatenaOttica::CreaComandi() {
  if (gMess) return;
  gMess = new G4GenericMessenger(&gFile, "/wc/output/", "uscita");
  gMess->DeclareProperty("catenaFile", gFile,
      "percorso di un CSV con la contabilita' della catena ottica del Cherenkov nell'acqua, una riga per evento "
      "(CatenaOttica.hh). Vuoto (di serie) = spenta. Richiede /wc/output/photonOrigin true.");
}

G4bool CatenaOttica::Attiva() { return !gFile.empty(); }

void CatenaOttica::InizioEvento() {
  if (!Attiva()) return;
  if (!gCont) { gCont = new long[NC]; gClad = new std::unordered_map<G4int, G4double>(); }
  for (int i = 0; i < NC; ++i) gCont[i] = 0;
  gClad->clear();
}

void CatenaOttica::Passo(const G4Step* step) {
  if (!gCont) return;
  const G4Track* tr = step->GetTrack();
  const auto* info = dynamic_cast<const OrigineFotone*>(tr->GetUserInformation());
  if (!info) {
    if (!gAvvisato) {
      G4Exception("CatenaOttica::Passo", "CatenaSenzaOrigine", JustWarning,
                  "fotoni senza etichetta d'origine: serve /wc/output/photonOrigin true");
      gAvvisato = true;
    }
    return;
  }
  if (info->Origine() != OrigineFotone::CherenkovAcqua) return;
  const G4VProcess* creatore = tr->GetCreatorProcess();
  const G4bool wls = creatore && creatore->GetProcessName() == "OpWLS";
  const G4StepPoint* pre = step->GetPreStepPoint();
  const G4StepPoint* post = step->GetPostStepPoint();
  const G4VPhysicalVolume* pvPre = pre->GetPhysicalVolume();
  const G4VPhysicalVolume* pvPost = post->GetPhysicalVolume();

  if (tr->GetCurrentStepNumber() == 1) {
    if (wls) gCont[WlsNati]++;
    else {
      gCont[CerNati]++;
      if (h_Planck * c_light / tr->GetVertexKineticEnergy() < 400. * nm) gCont[CerNatiUV]++;
    }
  }
  if (wls && InCladding(pvPre)) (*gClad)[tr->GetTrackID()] += step->GetStepLength();

  if (tr->GetTrackStatus() != fStopAndKill) return;
  const G4VProcess* pp = post->GetProcessDefinedStep();
  const G4String proc = pp ? pp->GetProcessName() : G4String("");

  if (!wls) {
    if (InPMT(pvPre)) gCont[CerPMT]++;
    else if (proc == "OpWLS") gCont[InCore(pvPre) ? CerWLS : InLastra(pvPre) ? CerWLSLastra : CerAltro]++;
    else if (proc == "OpAbsorption") {
      if (InAcqua(pvPre)) gCont[CerAbsAcqua]++;
      else if (InCore(pvPre)) gCont[CerAbsCore]++;
      else if (InCladding(pvPre)) gCont[CerAbsClad]++;
      else if (InHDPE(pvPre)) gCont[CerAbsHDPE]++;
      else if (InLastra(pvPre)) gCont[CerAbsLastra]++;
      else gCont[CerAltro]++;
    } else {
      // ucciso a un bordo: l'assorbimento sulla superficie (rivestimento, HDPE) ha come processo del passo
      // "Transportation" (il bordo lo decide G4OpBoundaryProcess, che uccide la traccia)
      if (InAcqua(pvPre) && pvPost && pvPost->GetName() == "TankPhys") gCont[CerAbsRivest]++;
      else if (InHDPE(pvPost) || InHDPE(pvPre)) gCont[CerAbsHDPE]++;
      else gCont[CerAltro]++;
    }
    if (getenv("CATENA_DEBUG") && gCont[CerAltro] > 0) {
      static G4ThreadLocal int nd = 0;
      if (nd++ < 40)
        G4cout << "[catena-debug] proc=" << proc << " pre=" << (pvPre ? pvPre->GetName() : "-") << " post="
               << (pvPost ? pvPost->GetName() : "-") << " bordo=" << (G4int)StatoBordo() << G4endl;
    }
    return;
  }
  // riemessi dalla WLS
  const G4LogicalVolume* lvNascita = tr->GetLogicalVolumeAtVertex();
  const G4bool daLastra = lvNascita && lvNascita->GetMaterial()->GetName().rfind("WC_Lastra", 0) == 0;
  if (InPMT(pvPre) && daLastra) gCont[WlsPMTLastra]++;
  else if (InPMT(pvPre)) {
    auto it = gClad->find(tr->GetTrackID());
    gCont[(it != gClad->end() && it->second > 1. * mm) ? WlsPMTClad : WlsPMTCore]++;
  } else if (proc == "OpWLS") gCont[WlsReWLS]++;
  else if (proc == "OpAbsorption" && InLastra(pvPre)) gCont[WlsAbsLastra]++;
  else if (proc == "OpAbsorption" && InCore(pvPre)) gCont[WlsAbsCore]++;
  else if (proc == "OpAbsorption" && InCladding(pvPre)) gCont[WlsAbsClad]++;
  else if (InAcqua(pvPre)) gCont[WlsUscitiAcqua]++;
  else if (!InCore(pvPre) && !InCladding(pvPre)) gCont[WlsUscitiAltrove]++;
  else gCont[WlsAltro]++;
  gClad->erase(tr->GetTrackID());
}

void CatenaOttica::FineEvento(G4int eventID) {
  if (!gCont) return;
  if (!gOut) {
    G4String f = gFile;
    if (G4Threading::IsWorkerThread()) {
      const auto p = f.rfind(".csv");
      const G4String suff = "_t" + std::to_string(G4Threading::G4GetThreadId());
      f = (p == std::string::npos) ? f + suff : f.substr(0, p) + suff + ".csv";
    }
    gOut = new std::ofstream(f);
    *gOut << "EventID";
    for (int i = 0; i < NC; ++i) *gOut << "," << kNomi[i];
    *gOut << "\n";
  }
  *gOut << eventID;
  for (int i = 0; i < NC; ++i) *gOut << "," << gCont[i];
  *gOut << "\n";
  gOut->flush();
}
