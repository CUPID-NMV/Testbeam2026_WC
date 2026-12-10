#include "SingleModuleDetector.hh"
#include "PMTSD.hh"
#include "FiberScintillation.hh"
#include "FiberWLS.hh"
#include "ScintPanel.hh"

#include "G4RunManager.hh"
#include "G4NistManager.hh"
#include "G4Box.hh"
#include "G4LogicalVolume.hh"
#include "G4PVPlacement.hh"
#include "G4SystemOfUnits.hh"
#include "G4MaterialPropertiesTable.hh"
#include "G4Tubs.hh"
#include "G4Torus.hh"
#include "G4RotationMatrix.hh"
#include "G4Transform3D.hh"
#include "G4SubtractionSolid.hh"
#include "G4SDManager.hh"
#include "G4OpticalSurface.hh"
#include "G4LogicalSkinSurface.hh"
#include "G4LogicalBorderSurface.hh"
#include "G4VisAttributes.hh"
#include "G4PhysicalVolumeStore.hh"
#include "G4LogicalVolumeStore.hh"
#include "G4SolidStore.hh"
#include "G4GeometryManager.hh"
#include "G4GenericMessenger.hh"
#include "G4Element.hh"

#include <algorithm>
#include <cmath>
#include <vector>

SingleModuleDetector::SingleModuleDetector(G4bool pannelli, G4bool estremita)
: G4VUserDetectorConstruction(), fPannelli(pannelli), fEstremita(estremita), fRiflettore("teflon"), fRaccordo(false), fScalaR(1.0), fScalaAbsAcqua(1.0), fAssClad(0.0), fMessenger(nullptr),
  fSpessore(2.0), fAltRastr(50.0), fAssPicco(0.45), fRastrWLS(true), fPosizione("foro"),
  fRiflettente(false), fRiflBordi(0.90), fMateriale("acrilico"), fRaggioCurva(40.0), fStrisce(0.0), fScintLastra(0.0), fRaggioFettine(0.0), fLargFettina(18.0), fGuida("rastrematura"),
  fRugosita(0.0), fRugositaFettine(0.0), fPerditaRifl(0.0), fVeloSpecchio("aria"), fAltSPila(28.0), fVentaglioPila("sopraS"), fIncartoStrisce("specchio"), fRiflTeflon(0.97), fMessLastra(nullptr) {
  fMessenger = new G4GenericMessenger(this, "/wc/ottica/", "ottica del prototipo (prima di /run/initialize)");
  fMessenger->DeclareProperty("riflettore", fRiflettore,
      "rivestimento interno del serbatoio: teflon (lambertiano, R 0.97, come prima) o mylar_al (alluminio speculare verso l'acqua)");
  fMessenger->DeclareProperty("raccordo", fRaccordo,
      "true: fibre fuori dall'acqua in un tubo di PMMA di 10 cm (diametri 10/8 mm), incollate, grasso ottico sul PMT");
  fMessenger->DeclareProperty("scalaRiflettivita", fScalaR, "fattore sulla riflettivita' del rivestimento (di serie 1)");
  // 2026-11-25: per vedere quanto deve assorbire l'acqua (demineralizzata, mesi nel tank) per dare la luce del testbeam
  fMessenger->DeclareProperty("scalaAssorbimentoAcqua", fScalaAbsAcqua, "fattore sulla lunghezza d'assorbimento dell'acqua (di serie 1)");
  // 2026-11-26: prova sui modi di cladding (luce intrappolata fra cladding e acqua/aria, che nel MC arriva tutta al PMT)
  fMessenger->DeclareProperty("assorbimentoCladding", fAssClad,
      "lunghezza d'assorbimento del cladding delle fibre in mm (di serie 0 = 10 m come prima); per esempio 50");
  if (fEstremita) {
    // 2026-12-04: lastre WLS alle estremita' (geometria single_estremita, SingleModuleDetectorEstremita.cc)
    fMessLastra = new G4GenericMessenger(this, "/wc/lastra/", "lastre di acrilico WLS alle estremita' (prima di /run/initialize)");
    fMessLastra->DeclareProperty("spessore", fSpessore, "spessore delle lastre in mm (di serie 2; 1, 2, 3, 5 nel piano)");
    fMessLastra->DeclareProperty("altezzaRastrematura", fAltRastr,
        "altezza in mm della rastrematura (o delle fettine) sotto il pelo dell'acqua (di serie 50); 0 = la massima: con "
        "posizione fondo le fettine partono subito dopo la curva della lastra, senza tratto verticale");
    fMessLastra->DeclareProperty("assorbimentoPicco", fAssPicco,
        "lunghezza d'assorbimento del WLS (bis-MSB) al picco di 350 nm, in mm (di serie 0.45: 50 mg/L come le piastre di Super-K)");
    fMessLastra->DeclareProperty("rastrematuraWLS", fRastrWLS,
        "true (di serie): rastrematura dello stesso acrilico WLS della lastra; false: PMMA normale come la bacchetta");
    // 2026-12-04 sera, utente: "Non facciamogli fare la curva tra la parte rettangolare e la rastrematura. Allinea la
    // parte rettangolare al centro del foro."
    fMessLastra->DeclareProperty("posizione", fPosizione,
        "foro (di serie): lastra centrata sull'asse del foro del PMT (X = +-440 mm), rastrematura dritta; "
        "parete: lastra a 1 mm dalla parete corta, rastrematura che piega di ~4 cm verso il foro (prove prova/prova2); "
        "fondo: lastra orizzontale sul fondo che alle estremita' curva in su in un tratto verticale sull'asse del foro, "
        "poi la rastrematura (opzione F, 4/12 sera)");
    fMessLastra->DeclareProperty("raggioCurva", fRaggioCurva,
        "posizione fondo: raggio interno della curva di 90 gradi fra lastra orizzontale e tratto verticale, mm (di serie 40)");
    // 2026-12-04 sera, utente: "Guida di luce tagliata a fettine per entrare nella finestra del fotocatodo"
    fMessLastra->DeclareProperty("strisce", fStrisce,
        "guida a fettine: larghezza in mm del bordo alto coperta dalle strisce (N x w; per l'H13543 18x18 mm: min(358, 324/"
        "spessore)). Le strisce non si costruiscono: una fascia sul bordo alto fa da fotocatodo, il resto e' a specchio. "
        "0 (di serie) = rastrematura, bacchetta e PMT");
    // 2026-12-05, utente: "Accendi la scintillazione e poi la riscaliamo di 100 volte"
    fMessLastra->DeclareProperty("scintillazione", fScintLastra,
        "scintillazione della lastra di PVT e delle fettine, fotoni/MeV (di serie 0 = spenta); i fotoni hanno Origine 5 "
        "e il ritardo d'emissione, per riscalarli in analisi (EJ-286: soppressa > 100 volte rispetto a un PVT normale)");
    fMessLastra->DeclareProperty("raggioFettine", fRaggioFettine,
        "raggio delle curve di piatto delle fettine in mm (di serie 0 = max(10 mm, 3 spessori)); con piu' altezza "
        "(/wc/lastra/altezzaRastrematura 0 e una curva della lastra piu' stretta) si possono usare raggi piu' grandi");
    fMessLastra->DeclareProperty("larghezzaFettina", fLargFettina,
        "larghezza delle fettine in mm (di serie 18: una colonna; 9: due colonne affiancate nel quadrato 18 x 18, il doppio "
        "delle fettine, torsione e curve piu' dolci; 4/12 sera)");
    // 2026-12-04 sera, utente: "si fai il MC corretto" (le fettine costruite)
    fMessLastra->DeclareProperty("guida", fGuida,
        "rastrematura (di serie): sul cilindro da 8 mm, H10721; fascia: fascia-fotocatodo ideale larga /wc/lastra/strisce; "
        "fettine: N = 18/spessore fettine da 18 mm equidistanziate sul bordo, ruotate di 90 gradi e curvate di piatto "
        "(a caramella) fino a stare una accanto all'altra in 18 x 18 mm sotto un PMT H13543 allo stesso posto sul "
        "coperchio (foro quadrato da 19 mm), nell'altezza della rastrematura; pila (2026-12-10): N = 18/spessore strisce "
        "da 18 mm equidistanziate sul bordo, senza torsione: una S nello spessore (/wc/lastra/altezzaSPila) le porta "
        "ognuna al suo strato, poi un ventaglio nel loro piano (profilo tagliato) le porta al centro, impilate in "
        "18 x 18 mm sotto lo stesso PMT H13543");
    // 2026-12-04 sera, utente: "mettiamo il riflettente su bordi e rastrematura"
    fMessLastra->DeclareProperty("riflettente", fRiflettente,
        "true: bordi della lastra (fondo e fianchi) e fianchi della rastrematura avvolti in uno specchio con un velo "
        "d'aria (riflessione totale dove c'e', se no lo specchio; dall'acqua specchio opaco). Di serie false");
    fMessLastra->DeclareProperty("riflettivita", fRiflBordi, "riflettivita' dello specchio di bordi e rastrematura (di serie 0.90)");
    // 2026-12-04 sera: i WLS di Luxium (utente: "si credo sara' la prossima cosa che testiamo")
    fMessLastra->DeclareProperty("materiale", fMateriale,
        "materiale WLS della lastra: acrilico (bis-MSB, di serie), bc480 o bc484 (PVT di Luxium, n 1.58/1.59; "
        "spettri del datasheet, del BC-480 supposti), ej286 (PVT di Eljen, n 1.58). Senza scintillazione");
    // 2026-12-10, bilancio della guida (utente: "ok" alla lista delle modifiche): qualita' delle superfici
    fMessLastra->DeclareProperty("rugosita", fRugosita,
        "rugosita' delle facce nude verso l'acqua (lastra piana, curva, tratto verticale; fettine e rastrematura se non "
        "c'e' /wc/lastra/riflettente), sigma_alpha in gradi del modello unified (microfaccette, riflessioni speculari "
        "sulla microfaccetta). Di serie 0 = lisce come prima");
    fMessLastra->DeclareProperty("rugositaFettine", fRugositaFettine,
        "rugosita' delle facce delle fettine avvolte nello specchio (con /wc/lastra/riflettente), sigma_alpha in gradi. "
        "ATTENZIONE: in Geant4 una superficie ruvida con lo specchio dietro (groundbackpainted) rende diffuso "
        "(lambertiano) anche lo specchio: e' un caso pessimistico. Di serie 0 = lisce, specchio speculare come prima");
    fMessLastra->DeclareProperty("perditaRiflessione", fPerditaRifl,
        "probabilita' di perdere il fotone a ogni urto sulle facce nude verso l'acqua (stesse facce di "
        "/wc/lastra/rugosita; REFLECTIVITY = 1 - p della superficie dielettrica), es. 0.0005, 0.001, 0.005. Di serie 0");
    // 2026-12-10, utente: "mettila nel MC e fai i test che abbiamo fatto questa mattina anche per la pila"
    fMessLastra->DeclareProperty("altezzaSPila", fAltSPila,
        "guida a pila: altezza in mm della S nello spessore con cui ogni striscia va al suo strato (di serie 28)");
    fMessLastra->DeclareProperty("ventaglioPila", fVentaglioPila,
        "guida a pila: sopraS (di serie: il ventaglio nel piano comincia dove finisce la S, strati nell'ordine delle "
        "strisce) o tutto (ventaglio su tutta l'altezza, sovrapposto alla S; strati alternati, prima le strisce pari "
        "poi le dispari, perche' due strisce vicine sul bordo si avvicinano in y prima che la S le separi in x)");
    // 2026-12-10, utente: "procedi con il teflon"
    fMessLastra->DeclareProperty("incartoStrisce", fIncartoStrisce,
        "incarto delle fettine o delle strisce della pila (con /wc/lastra/riflettente): specchio (di serie, come prima: "
        "speculare, R = /wc/lastra/riflettivita) o teflon (diffusore lambertiano, R = /wc/lastra/riflettivitaTeflon). "
        "In tutti e due i casi fra plastica e incarto c'e' il velo di /wc/lastra/veloSpecchio");
    fMessLastra->DeclareProperty("riflettivitaTeflon", fRiflTeflon,
        "riflettivita' dell'incarto di Teflon delle strisce (di serie 0.97, come il rivestimento della tanica a 450 nm)");
    fMessLastra->DeclareProperty("veloSpecchio", fVeloSpecchio,
        "cosa c'e' fra la plastica e lo specchio di bordi, rastrematura e fettine (con /wc/lastra/riflettente): aria (di "
        "serie, come prima: riflessione totale contro l'aria) o acqua (avvolgimento bagnato: n 1.333)");
  }
}

SingleModuleDetector::~SingleModuleDetector() { delete fMessenger; delete fMessLastra; }

G4VPhysicalVolume* SingleModuleDetector::Construct() {
  G4NistManager* nist = G4NistManager::Instance();
  G4Material* air    = nist->FindOrBuildMaterial("G4_AIR");
  G4Material* hdpe   = nist->FindOrBuildMaterial("G4_POLYETHYLENE");
  G4Material* water  = nist->FindOrBuildMaterial("G4_WATER");
  G4Material* glass  = nist->FindOrBuildMaterial("G4_GLASS_PLATE");
  G4Material* coreMat = nist->FindOrBuildMaterial("G4_POLYSTYRENE");
  G4Material* cladMat = nist->FindOrBuildMaterial("G4_PLEXIGLASS");

  // =======================================================
  // --- PROPRIETA' OTTICHE ---
  // =======================================================
  G4double energy[] = {2.0*eV, 5.0*eV};
  const G4int nEntries = 2;

  G4double rIndexAir[] = {1.00, 1.00};
  G4MaterialPropertiesTable* mptAir = new G4MaterialPropertiesTable();
  mptAir->AddProperty("RINDEX", energy, rIndexAir, nEntries);
  air->SetMaterialPropertiesTable(mptAir);

  // Acqua deionizzata: proprieta' ottiche realistiche (da Testbeam2026_WC)
  G4double energyWater[] = {1.77*eV, 2.07*eV, 2.48*eV, 3.10*eV, 4.13*eV};
  const G4int nWater = 5;
  G4double rIndexWater[] = {1.331, 1.333, 1.338, 1.344, 1.357};
  G4double absWater[]    = {12.0*m, 10.0*m, 8.0*m, 3.0*m, 0.5*m};
  for (G4int i = 0; i < nWater; ++i) absWater[i] *= fScalaAbsAcqua;
  G4double rayleighWater[] = {5.0*m, 3.0*m, 1.5*m, 0.5*m, 0.1*m};
  G4MaterialPropertiesTable* mptWater = new G4MaterialPropertiesTable();
  mptWater->AddProperty("RINDEX",    energyWater, rIndexWater,   nWater);
  mptWater->AddProperty("ABSLENGTH", energyWater, absWater,      nWater);
  mptWater->AddProperty("RAYLEIGH",  energyWater, rayleighWater, nWater);
  water->SetMaterialPropertiesTable(mptWater);

  G4double rIndexGlass[] = {1.50, 1.50};
  G4double absGlass[]    = {0.1*mm, 0.1*mm};
  G4MaterialPropertiesTable* mptGlass = new G4MaterialPropertiesTable();
  mptGlass->AddProperty("RINDEX", energy, rIndexGlass, nEntries);
  mptGlass->AddProperty("ABSLENGTH", energy, absGlass, nEntries);
  glass->SetMaterialPropertiesTable(mptGlass);

  G4double rIndexHDPE[] = {1.50, 1.50};
  G4double absHDPE[]    = {0.001*mm, 0.001*mm};
  G4MaterialPropertiesTable* mptHDPE = new G4MaterialPropertiesTable();
  mptHDPE->AddProperty("RINDEX", energy, rIndexHDPE, nEntries);
  mptHDPE->AddProperty("ABSLENGTH", energy, absHDPE, nEntries);
  hdpe->SetMaterialPropertiesTable(mptHDPE);

  G4OpticalSurface* hdpeSurface = new G4OpticalSurface("HDPESurface");
  hdpeSurface->SetType(dielectric_metal);
  hdpeSurface->SetModel(unified);
  hdpeSurface->SetFinish(ground);
  G4MaterialPropertiesTable* mptHDPESurf = new G4MaterialPropertiesTable();
  G4double hdpeRefl[] = {0.90, 0.90};
  mptHDPESurf->AddProperty("REFLECTIVITY", energy, hdpeRefl, nEntries);
  hdpeSurface->SetMaterialPropertiesTable(mptHDPESurf);

  // Teflon (PTFE): riflettore Lambertian, riflettivita' energy-dependent (da Testbeam2026_WC)
  G4OpticalSurface* teflonSurface = new G4OpticalSurface("TeflonSurface");
  teflonSurface->SetType(dielectric_metal);
  teflonSurface->SetModel(unified);
  teflonSurface->SetFinish(groundfrontpainted);
  G4MaterialPropertiesTable* mptTeflon = new G4MaterialPropertiesTable();
  G4double energyTeflon[] = {2.755*eV, 3.099*eV, 4.132*eV, 4.959*eV};
  const G4int nTeflon = 4;
  G4double teflonRefl[] = {0.97, 0.96, 0.935, 0.91};
  for (G4int i = 0; i < nTeflon; ++i) teflonRefl[i] = std::min(1.0, teflonRefl[i] * fScalaR);
  mptTeflon->AddProperty("REFLECTIVITY", energyTeflon, teflonRefl, nTeflon);
  teflonSurface->SetMaterialPropertiesTable(mptTeflon);

  // Il prototipo vero (utente, 2026-11-25): niente Teflon, una pellicola di PE alluminizzata con l'alluminio verso
  // l'acqua, su tutte le facce; si assume mylar alluminizzato da 0.1 mm. Riflettore metallico speculare. Riflettivita'
  // dell'alluminio a incidenza normale IN ACQUA (n 1.33) dalle costanti ottiche (Rakic 1995):
  // R = ((n_w - n)^2 + k^2) / ((n_w + n)^2 + k^2): 0.877 a 700 nm, 0.89-0.91 da 600 a 250 nm.
  G4OpticalSurface* mylarSurface = new G4OpticalSurface("MylarAlSurface");
  mylarSurface->SetType(dielectric_metal);
  mylarSurface->SetModel(unified);
  mylarSurface->SetFinish(polished);
  G4double energyAl[] = {1.771*eV, 2.066*eV, 2.480*eV, 2.755*eV, 3.100*eV, 3.542*eV, 4.133*eV, 4.959*eV};
  G4double reflAl[]   = {0.877,    0.892,    0.901,    0.902,    0.903,    0.905,    0.906,    0.908};
  const G4int nAl = 8;
  for (G4int i = 0; i < nAl; ++i) reflAl[i] = std::min(1.0, reflAl[i] * fScalaR);
  G4MaterialPropertiesTable* mptMylar = new G4MaterialPropertiesTable();
  mptMylar->AddProperty("REFLECTIVITY", energyAl, reflAl, nAl);
  mylarSurface->SetMaterialPropertiesTable(mptMylar);
  if (fRiflettore != "teflon" && fRiflettore != "mylar_al")
    G4Exception("SingleModuleDetector", "Riflettore", FatalException, ("/wc/ottica/riflettore: teflon o mylar_al, non " + fRiflettore).c_str());
  G4OpticalSurface* rivestimento = (fRiflettore == "mylar_al") ? mylarSurface : teflonSurface;
  G4cout << "[ottica] rivestimento " << fRiflettore << " (riflettivita' x " << fScalaR << "), raccordo del fascio "
         << (fRaccordo ? "PMMA 10 cm + colla + grasso" : "foro d'aria 9 mm (come prima)")
         << ", assorbimento dell'acqua x " << fScalaAbsAcqua
         << ", cladding " << (fAssClad > 0 ? std::to_string(fAssClad) + " mm" : G4String("10 m (di serie)")) << G4endl;

  G4double rIndexClad[] = {1.49, 1.49};
  G4double absClad[]    = {10.0*m, 10.0*m};
  if (fAssClad > 0) absClad[0] = absClad[1] = fAssClad*mm;
  G4MaterialPropertiesTable* mptClad = new G4MaterialPropertiesTable();
  mptClad->AddProperty("RINDEX", energy, rIndexClad, nEntries);
  mptClad->AddProperty("ABSLENGTH", energy, absClad, nEntries);
  cladMat->SetMaterialPropertiesTable(mptClad);

  // Proprieta' BCF-9995XL
  G4double energyWLS[] = {2.066*eV, 2.480*eV, 2.818*eV, 3.139*eV, 3.220*eV, 3.542*eV, 4.133*eV, 4.428*eV};
  const G4int nWLS = 8;
  G4double rIndexCore[] = {1.60, 1.60, 1.60, 1.60, 1.60, 1.60, 1.60, 1.60};
  // Attenuazione del nucleo: "oltre 4 m" nel datasheet (fibra da 1 mm,
  // fotodiodo al silicio); qui il limite, 4 m. Fino al 2026-10-31: 2.5 m.
  G4double absCore[]    = {4.0*m, 4.0*m, 4.0*m, 4.0*m, 4.0*m, 4.0*m, 4.0*m, 4.0*m};
  G4MaterialPropertiesTable* mptCore = new G4MaterialPropertiesTable();
  mptCore->AddProperty("RINDEX", energyWLS, rIndexCore, nWLS);
  mptCore->AddProperty("ABSLENGTH", energyWLS, absCore, nWLS);
  FiberWLS::AddAbsorption(mptCore);   // spettri del datasheet: vedi FiberWLS.hh
  FiberWLS::AddEmission(mptCore);
  mptCore->AddConstProperty("WLSMEANNUMBERPHOTONS", 0.75);
  coreMat->SetMaterialPropertiesTable(mptCore);
  // Scintillazione del polistirene del nucleo: vedi FiberScintillation.hh
  FiberScintillation::Get().Apply(coreMat, mptCore);

  // =======================================================
  // --- MONDO E TANK ---
  // =======================================================
  // Y/Z = 3.5 m (non 3 m): il piano di generazione mu_lngs ha
  // semiestensione 3250 mm e deve restare dentro il volume mondo,
  // altrimenti i primari generati oltre ±3 m vanno in crash (G4Navigator
  // fuori volume).
  G4Box* solidWorld = new G4Box("World", 9.*m, 3.5*m, 3.5*m);
  G4LogicalVolume* logicWorld = new G4LogicalVolume(solidWorld, air, "World");
  G4VPhysicalVolume* physWorld = new G4PVPlacement(0, G4ThreeVector(), logicWorld, "World", 0, false, 0);

  G4double tankX = 490.0*mm, tankY = 190.0*mm, tankZ = 60.0*mm;
  G4double waterX = 480.0*mm, waterY = 180.0*mm, waterZ = 50.0*mm;

  // =======================================================
  // --- PARAMETRI GEOMETRIA FIBRE E PMT ---
  // =======================================================
  const G4double x_st1           = 380.0 * mm;
  FiberScintillation::Get().SetEndX(x_st1);   // oltre: fibre verso i PMT
  const G4double pettine_semiX   = 5.0 * mm;
  const G4double x_pettine_exit  = x_st1 + pettine_semiX;
  const G4double x_drittino      = 3.0 * mm;
  const G4double x_curve_start   = x_pettine_exit + x_drittino;
  const G4double X_PMT           = 440.0 * mm;
  const G4double Z_PMT_center    = tankZ - 0.5*mm;
  const G4double z_inizio_bundle = 35.0 * mm;
  const G4double bundle_in_water_len = waterZ - z_inizio_bundle;
  const G4double bundle_in_hdpe_len  = (Z_PMT_center - 0.5*mm) - waterZ;
  const G4double bezier_dX       = X_PMT - x_curve_start;
  const int N_BEZIER_SEG = 20;

  // =======================================================
  // --- TANK CON FORI PMT ---
  // =======================================================
  G4VSolid* solidTank = new G4Box("BaseTankBox", tankX, tankY, tankZ);
  // col raccordo il foro nel coperchio e' quello del tubo di PMMA (diametro esterno 10 mm); in single_estremita lo
  // stesso foro, con dentro la bacchetta di PMMA da 8 mm
  // con le fettine o la pila (PMT H13543, 18 x 18 mm) il foro e' quadrato, 19 x 19 mm
  G4VSolid* subHole = (fEstremita && (fGuida == "fettine" || fGuida == "pila"))
      ? static_cast<G4VSolid*>(new G4Box("SubHole", 9.5*mm, 9.5*mm, 5.0*mm))
      : static_cast<G4VSolid*>(new G4Tubs("SubHole", 0, (fRaccordo || fEstremita ? 5.0 : 3.8)*mm, 5.0*mm, 0, 360*deg));
  G4ThreeVector holePosR( X_PMT, 0, 55.0*mm);
  G4ThreeVector holePosL(-X_PMT, 0, 55.0*mm);
  solidTank = new G4SubtractionSolid("Tank_Hole_R", solidTank, subHole, nullptr, holePosR);
  solidTank = new G4SubtractionSolid("Tank_Hole_L", solidTank, subHole, nullptr, holePosL);

  G4LogicalVolume* logicTank = new G4LogicalVolume(solidTank, hdpe, "TankLogic");
  G4VisAttributes* tankVis = new G4VisAttributes(G4Colour(0.7, 0.7, 0.7, 0.3));
  tankVis->SetForceWireframe(true);
  logicTank->SetVisAttributes(tankVis);
  G4VPhysicalVolume* physTank = new G4PVPlacement(0, G4ThreeVector(), logicTank, "TankPhys", logicWorld, false, 0, true);
  new G4LogicalSkinSurface("TankHDPESkin", logicTank, hdpeSurface);

  G4VSolid* solidWater = new G4Box("WaterBox", waterX, waterY, waterZ);
  G4LogicalVolume* logicWater = new G4LogicalVolume(solidWater, water, "WaterLogic");
  G4VisAttributes* waterVis = new G4VisAttributes(G4Colour(0.0, 0.5, 1.0, 0.15));
  waterVis->SetForceSolid(true);
  logicWater->SetVisAttributes(waterVis);
  G4VPhysicalVolume* physWater = new G4PVPlacement(0, G4ThreeVector(), logicWater, "WaterPhys", logicTank, false, 0, true);

  new G4LogicalBorderSurface("TeflonBorder", physWater, physTank, rivestimento);

  if (fEstremita) {
    // single_estremita: niente fibre ne' pettini; lastre, rastremature, bacchette e PMT (H10721, r 4 mm)
    CostruisciEstremita(logicWorld, logicWater, physWater, glass, X_PMT, Z_PMT_center, waterX, waterY, waterZ);
  } else {
    // =======================================================
    // --- STRUMENTI PER LE FIBRE ---
    // =======================================================
    G4double cladR = 0.5*mm, coreR = 0.47*mm, pitch = 1.05*mm;

    auto makeStraight = [&](G4double len, G4String name) -> G4LogicalVolume* {
        if (len <= 0) return nullptr;
        G4Tubs* sClad = new G4Tubs(name+"_Clad", 0, cladR, len/2.0, 0, 360*deg);
        G4Tubs* sCore = new G4Tubs(name+"_Core", 0, coreR, len/2.0, 0, 360*deg);
        G4LogicalVolume* lClad = new G4LogicalVolume(sClad, cladMat, name+"_CladLog");
        G4LogicalVolume* lCore = new G4LogicalVolume(sCore, coreMat, name+"_CoreLog");
        new G4PVPlacement(0, G4ThreeVector(), lCore, "core", lClad, false, 0, false);
        lCore->SetVisAttributes(G4VisAttributes::GetInvisible());
        return lClad;
    };

    G4VisAttributes* bundleVis = new G4VisAttributes(G4Colour(1.0, 0.0, 0.0, 1.0));
    bundleVis->SetForceSolid(true);

    auto placeTubeBetween = [&](G4LogicalVolume* mother,
                                const G4ThreeVector& P1, const G4ThreeVector& P2,
                                const G4String& name, int copyId) {
        G4ThreeVector delta = P2 - P1;
        G4double L = delta.mag();
        if (L < 1e-6) return;
        G4ThreeVector dir = delta.unit();
        G4ThreeVector zaxis(0, 0, 1);
        G4ThreeVector axis = zaxis.cross(dir);
        G4RotationMatrix rot;
        if (axis.mag() > 1e-9) {
            G4double dot = std::max(-1.0, std::min(1.0, zaxis.dot(dir)));
            rot.rotate(std::acos(dot), axis.unit());
        }
        G4ThreeVector center = 0.5 * (P1 + P2);
        G4LogicalVolume* lTube = makeStraight(L, name);
        if (!lTube) return;
        lTube->SetVisAttributes(bundleVis);
        G4Transform3D trR(rot, center);
        new G4PVPlacement(trR, lTube, name+"_R", mother, false, copyId, false);
        G4Transform3D trMirrorL = G4RotateZ3D(180*deg);
        new G4PVPlacement(trMirrorL * trR, lTube, name+"_L", mother, false, copyId, false);
    };

    // =======================================================
    // --- PATTERN ESAGONALE 37 FIBRE ---
    // =======================================================
    std::vector<G4ThreeVector> hexPos37(37);
    int hIdx = 0;
    hexPos37[hIdx++] = G4ThreeVector(0, 0, 0);
    for (int i = 0; i < 6;  i++) hexPos37[hIdx++] = G4ThreeVector(pitch*std::cos(i*60*deg),  pitch*std::sin(i*60*deg),  0);
    for (int i = 0; i < 12; i++) hexPos37[hIdx++] = G4ThreeVector(2*pitch*std::cos(i*30*deg), 2*pitch*std::sin(i*30*deg), 0);
    for (int i = 0; i < 18; i++) hexPos37[hIdx++] = G4ThreeVector(3*pitch*std::cos(i*20*deg), 3*pitch*std::sin(i*20*deg), 0);

    G4LogicalVolume* lSt1      = makeStraight(x_pettine_exit, "F_St1");
    G4LogicalVolume* lDrittino = makeStraight(x_drittino,     "F_Drittino");
    G4LogicalVolume* lBunWater = makeStraight(bundle_in_water_len, "F_BunWater");
    G4LogicalVolume* lBunHDPE  = makeStraight(bundle_in_hdpe_len,  "F_BunHDPE");
    if (lSt1)      lSt1->SetVisAttributes(bundleVis);
    if (lDrittino) lDrittino->SetVisAttributes(bundleVis);
    if (lBunWater) lBunWater->SetVisAttributes(bundleVis);
    if (lBunHDPE)  lBunHDPE->SetVisAttributes(bundleVis);

    // =======================================================
    // --- SUPPORTO MECCANICO (PETTINE) ---
    // =======================================================
    G4Box* sSupportBase = new G4Box("SupportBase", pettine_semiX, 180.0*mm, 12.5*mm);
    G4VSolid* sSupport = sSupportBase;
    G4Tubs* sHole = new G4Tubs("FiberHole", 0.0, 0.6*mm, 6.0*mm, 0, 360*deg);
    G4RotationMatrix* rotHole = new G4RotationMatrix();
    rotHole->rotateY(90*deg);

    std::vector<int> fiberRank(37);
    for (int i = 0; i < 37; i++) fiberRank[i] = i;
    std::sort(fiberRank.begin(), fiberRank.end(), [&](int a, int b){
        if (std::abs(hexPos37[a].y() - hexPos37[b].y()) > 1e-3) return hexPos37[a].y() > hexPos37[b].y();
        return hexPos37[a].x() > hexPos37[b].x();
    });
    std::vector<int> combPosForFiber(37);
    for (int i = 0; i < 37; i++) combPosForFiber[fiberRank[i]] = i;

    for (int i = 0; i < 37; i++) {
        G4double holeY = (18.0 - i) * 8.0 * mm;
        sSupport = new G4SubtractionSolid("Support_Hole_"+std::to_string(i), sSupport, sHole, rotHole, G4ThreeVector(0, holeY, 0));
    }

    G4LogicalVolume* lSupport = new G4LogicalVolume(sSupport, hdpe, "SupportLogic");
    new G4LogicalSkinSurface("SupportHDPESkin", lSupport, hdpeSurface);
    G4VisAttributes* suppVis = new G4VisAttributes(G4Colour(0.4, 0.4, 0.4, 1.0));
    suppVis->SetForceSolid(true);
    lSupport->SetVisAttributes(suppVis);
    new G4PVPlacement(0, G4ThreeVector( x_st1, 0, 0), lSupport, "PhysSupport_R", logicWater, false, 0, false);
    new G4PVPlacement(0, G4ThreeVector(-x_st1, 0, 0), lSupport, "PhysSupport_L", logicWater, false, 1, false);

    // =======================================================
    // --- ASSEMBLAGGIO FIBRE ---
    // =======================================================
    G4Transform3D trMirrorL = G4RotateZ3D(180*deg);

    for (int f = 0; f < 37; f++) {
        G4double y_comb       = (18.0 - combPosForFiber[f]) * 8.0 * mm;
        G4double x_bun_offset = hexPos37[f].x();
        G4double y_bun        = hexPos37[f].y();

        // 1. Tratto pettine dritto
        if (lSt1) {
            G4Transform3D trSt1 = G4Translate3D(x_pettine_exit/2.0, y_comb, 0) * G4RotateY3D(90*deg);
            new G4PVPlacement(trSt1,            lSt1, "P_St1_R", logicWater, false, f, false);
            new G4PVPlacement(trMirrorL * trSt1, lSt1, "P_St1_L", logicWater, false, f, false);
        }

        // 2. Tratto drittino
        if (lDrittino) {
            G4Transform3D trDrt = G4Translate3D(x_pettine_exit + x_drittino/2.0, y_comb, 0) * G4RotateY3D(90*deg);
            new G4PVPlacement(trDrt,             lDrittino, "P_Drt_R", logicWater, false, f, false);
            new G4PVPlacement(trMirrorL * trDrt, lDrittino, "P_Drt_L", logicWater, false, f, false);
        }

        // 3. Curva Bezier 3D
        auto gamma = [&](G4double t) -> G4ThreeVector {
            G4double X = x_curve_start + bezier_dX * (2*t - t*t) + x_bun_offset * (3*t*t - 2*t*t*t);
            G4double Y = y_comb + (y_bun - y_comb) * (3*t*t - 2*t*t*t);
            G4double Z = z_inizio_bundle * t * t;
            return G4ThreeVector(X, Y, Z);
        };

        for (int k = 0; k < N_BEZIER_SEG; k++) {
            G4ThreeVector Pa = gamma((G4double)k / N_BEZIER_SEG);
            G4ThreeVector Pb = gamma((G4double)(k+1) / N_BEZIER_SEG);
            G4String segName = "F_Bz_" + std::to_string(f) + "_" + std::to_string(k);
            placeTubeBetween(logicWater, Pa, Pb, segName, f);
        }

        // 4. Bundle verticale in acqua
        if (lBunWater) {
            G4double zCW = 0.5 * (z_inizio_bundle + waterZ);
            G4Transform3D trBW = G4Translate3D(X_PMT + x_bun_offset, y_bun, zCW);
            new G4PVPlacement(trBW,             lBunWater, "P_BunW_R", logicWater, false, f, false);
            new G4PVPlacement(trMirrorL * trBW, lBunWater, "P_BunW_L", logicWater, false, f, false);
        }

        // 5. Bundle verticale in HDPE (dentro il foro, nel World); col raccordo il fascio sta nel tubo di PMMA (sotto)
        if (lBunHDPE && !fRaccordo) {
            G4double zCH = waterZ + bundle_in_hdpe_len/2.0;
            G4Transform3D trBH = G4Translate3D(X_PMT + x_bun_offset, y_bun, zCH);
            new G4PVPlacement(trBH,             lBunHDPE, "P_BunH_R", logicWorld, false, f, false);
            new G4PVPlacement(trMirrorL * trBH, lBunHDPE, "P_BunH_L", logicWorld, false, f, false);
        }
    }

    // =======================================================
    // --- PMT ---
    // =======================================================
    G4VisAttributes* pmtVis = new G4VisAttributes(G4Colour(0.0, 0.0, 1.0, 0.8));
    pmtVis->SetForceSolid(true);
    G4VSolid* sPMT = new G4Tubs("SolidPMT", 0, 3.8*mm, 0.5*mm, 0, 360*deg);
    G4LogicalVolume* lPMT_R = new G4LogicalVolume(sPMT, glass, "LogicPMT_R");
    G4LogicalVolume* lPMT_L = new G4LogicalVolume(sPMT, glass, "LogicPMT_L");
    lPMT_R->SetVisAttributes(pmtVis);
    lPMT_L->SetVisAttributes(pmtVis);
    G4double zPMT = Z_PMT_center;
    if (fRaccordo) {
      // Il raccordo vero (utente, 2026-11-25): le fibre escono dall'acqua ed entrano in un tubo di PMMA trasparente lungo
      // 10 cm (diametro esterno 10 mm, interno 8 mm), incollate con colla ottica; il tubo e' accoppiato al vetro del PMT
      // con grasso ottico. Qui: tubo dal pelo dell'acqua (z = 50 mm) a z = 150 mm, colla nel foro del tubo con le 37
      // fibre dentro, 0.1 mm di grasso, poi il vetro del PMT (il fotocatodo, r 3.8 mm). Materiali coi nomi "WC_" per non
      // toccare quelli dei pannelli ("Pan_"): colla n 1.56 (tipo EJ-500), grasso n 1.465 (silicone).
      const G4double lenTubo = 100.0*mm, rEst = 5.0*mm, rInt = 4.0*mm, spGrasso = 0.1*mm;
      G4Element* elC = nist->FindOrBuildElement("C");
      G4Element* elH = nist->FindOrBuildElement("H");
      G4Element* elO = nist->FindOrBuildElement("O");
      G4Element* elSi = nist->FindOrBuildElement("Si");
      G4Material* colla = new G4Material("WC_ColLaOttica", 1.2*g/cm3, 3);
      colla->AddElement(elC, 18); colla->AddElement(elH, 20); colla->AddElement(elO, 3);
      G4Material* grasso = new G4Material("WC_GrassoOttico", 1.0*g/cm3, 4);
      grasso->AddElement(elSi, 1); grasso->AddElement(elO, 1); grasso->AddElement(elC, 2); grasso->AddElement(elH, 6);
      G4double nColla[] = {1.56, 1.56}, nGrasso[] = {1.465, 1.465}, abs1m[] = {1.0*m, 1.0*m};
      G4MaterialPropertiesTable* mptColla = new G4MaterialPropertiesTable();
      mptColla->AddProperty("RINDEX", energy, nColla, nEntries); mptColla->AddProperty("ABSLENGTH", energy, abs1m, nEntries);
      colla->SetMaterialPropertiesTable(mptColla);
      G4MaterialPropertiesTable* mptGrasso = new G4MaterialPropertiesTable();
      mptGrasso->AddProperty("RINDEX", energy, nGrasso, nEntries); mptGrasso->AddProperty("ABSLENGTH", energy, abs1m, nEntries);
      grasso->SetMaterialPropertiesTable(mptGrasso);
      // tubo di PMMA (stesso materiale e stesse proprieta' del cladding: G4_PLEXIGLASS, n 1.49)
      G4LogicalVolume* lTubo = new G4LogicalVolume(new G4Tubs("TuboPMMA", 0, rEst, lenTubo/2, 0, 360*deg), cladMat, "TuboPMMALogic");
      G4LogicalVolume* lColla = new G4LogicalVolume(new G4Tubs("CollaTubo", 0, rInt, lenTubo/2, 0, 360*deg), colla, "CollaTuboLogic");
      new G4PVPlacement(0, G4ThreeVector(), lColla, "CollaTubo", lTubo, false, 0, true);
      G4LogicalVolume* lFibTubo = makeStraight(lenTubo, "F_BunTubo");
      lFibTubo->SetVisAttributes(bundleVis);
      for (int f = 0; f < 37; f++)
        new G4PVPlacement(0, G4ThreeVector(hexPos37[f].x(), hexPos37[f].y(), 0), lFibTubo, "P_BunTubo", lColla, false, f, true);
      const G4double zTubo = waterZ + lenTubo/2;
      G4Transform3D trTuboR = G4Translate3D(X_PMT, 0, zTubo);
      new G4PVPlacement(trTuboR, lTubo, "TuboPMMA_R", logicWorld, false, 0, true);
      new G4PVPlacement(trMirrorL * trTuboR, lTubo, "TuboPMMA_L", logicWorld, false, 1, true);
      G4LogicalVolume* lGrasso = new G4LogicalVolume(new G4Tubs("Grasso", 0, rEst, spGrasso/2, 0, 360*deg), grasso, "GrassoLogic");
      const G4double zGrasso = waterZ + lenTubo + spGrasso/2;
      new G4PVPlacement(0, G4ThreeVector( X_PMT, 0, zGrasso), lGrasso, "Grasso_R", logicWorld, false, 0, true);
      new G4PVPlacement(0, G4ThreeVector(-X_PMT, 0, zGrasso), lGrasso, "Grasso_L", logicWorld, false, 1, true);
      zPMT = waterZ + lenTubo + spGrasso + 0.5*mm;
    }
    new G4PVPlacement(0, G4ThreeVector( X_PMT, 0, zPMT), lPMT_R, "PhysPMT_R", logicWorld, false, 0, fRaccordo);
    new G4PVPlacement(0, G4ThreeVector(-X_PMT, 0, zPMT), lPMT_L, "PhysPMT_L", logicWorld, false, 0, fRaccordo);
  }  // fine del ramo con le fibre

  // =======================================================
  // --- PANNELLI SCINTILLATORI SOTTO IL SERBATOIO (solo "single_pan3") ---
  // =======================================================
  // Il montaggio al LNGS: tre pannelli identici (ScintPanel) impilati, con
  // gli housing a contatto e i SiPM tutti dalla stessa parte (-x), lati
  // lunghi paralleli al serbatoio. Il WC resta nell'origine; posizione
  // misurata sul montaggio (2026-10-30), dai bordi esterni:
  //  - il lato corto del serbatoio a +x sta 130 mm dentro il lato corto
  //    dell'housing senza SiPM;
  //  - il lato lungo a -y sta 100 mm dentro il bordo destro dell'housing,
  //    destro guardando i pannelli dal lato dei SiPM;
  //  - il fondo del serbatoio sta 10 mm sopra l'alluminio del pannello alto.
  // Copy number: 0 = il pannello piu' alto, 2 = il piu' basso.
  if (fPannelli) {
    const G4double dalLatoSenzaSiPM = 130.0*mm;
    const G4double dalBordoDestro   = 100.0*mm;
    const G4double sopraIlPannello  =  10.0*mm;
    const G4ThreeVector lo = ScintPanel::kHousingLo, hi = ScintPanel::kHousingHi;
    const G4double xc = tankX + dalLatoSenzaSiPM - hi.x();    // housing a +x oltre il serbatoio
    const G4double yc = -tankY - dalBordoDestro - lo.y();     // housing a -y oltre il serbatoio
    const G4double zc = -tankZ - sopraIlPannello - hi.z();
    const G4double passo = hi.z() - lo.z();   // housing a contatto: 63.5 mm
    for (G4int k = 0; k < 3; k++)
      ScintPanel::Get().Place(physWorld, G4ThreeVector(xc, yc, zc - k*passo), k);
  }

  return physWorld;
}

void SingleModuleDetector::ConstructSDandField() {
    // PMT_SD_L / PMT_SD_R: mappati a pmtID 0 e 1 in PMTSD.cc
    SetSensitiveDetector("LogicPMT_R", new PMTSD("PMT_SD_R"), true);
    SetSensitiveDetector("LogicPMT_L", new PMTSD("PMT_SD_L"), true);
    // I SiPM dei pannelli non hanno SD: li conta SteppingAction
}
