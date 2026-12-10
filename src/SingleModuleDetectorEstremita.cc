// Geometria single_estremita (2026-12-04): opzione E2 del piano della lastra (PIANO_LASTRA_SCINTILLATORE.md).
// Utente: "io farei oltre la fase 0 solo la fase 1 con opzione E2 ovviamente con il nuovo PMT e il teflon. La geometria
// resta esattamente la stessa quindi i PMT restano dove sono. [...] modifica il MC prevedendo spessore piastre 1 2 3 e 5".
//
// Tutto come nella single (tanica, acqua, rivestimento, foro nel coperchio e PMT a X = +-440 mm sopra 10 cm di PMMA, come
// col raccordo vero), ma SENZA fibre e senza pettini. Su ognuna delle due pareti corte, nell'acqua:
//  - una LASTRA di acrilico con bis-MSB (spostatore di lunghezza d'onda non scintillante, come le piastre dell'OD di
//    Super-K, NIM A 501 (2003) 418), spessa /wc/lastra/spessore, larga 358 mm, a 1 mm dai fianchi e dal fondo, fino a
//    z = 50 - /wc/lastra/altezzaRastrematura. Con /wc/lastra/posizione foro (di serie dal 4/12 sera) centrata sull'asse
//    del foro del PMT (X = +-440 mm, ~40 mm d'acqua dietro); con "parete" a 1 mm dalla parete corta (prima versione);
//  - sopra, una RASTREMATURA (solido tessellato) dal bordo alto della lastra (358 mm x spessore) a un cilindro da 8 mm
//    sotto il foro del PMT, al pelo dell'acqua (z = 50 mm, X = +-440 mm); dritta con "foro", piegata verso il foro con
//    "parete"; di serie dello stesso acrilico WLS;
//  - con /wc/lastra/riflettente true (utente, 4/12 sera: "mettiamo il riflettente su bordi e rastrematura") i bordi della
//    lastra (fondo e fianchi, con volumi d'aria da 0.1 mm) e i fianchi della rastrematura sono avvolti in uno specchio
//    con un velo d'aria: dall'acrilico riflessione totale dove c'e', se no lo specchio (R = /wc/lastra/riflettivita,
//    speculare); dall'acqua specchio opaco. Le facce grandi della lastra restano nude (raccolgono il Cherenkov);
//  - nel foro del coperchio, una BACCHETTA di PMMA normale da 8 mm dal pelo dell'acqua al PMT (~9 mm), 0.1 mm di
//    grasso, il vetro del PMT con r = 4 mm (H10721-210, area efficace 8 mm; la QE in analisi) nel foro, con la faccia
//    esterna a filo del coperchio come nella single (utente 2026-12-04: "il PMT ha la finestra praticamente attaccata
//    alla parete esterna della tanica"). Fino al 4/12 sera la bacchetta era lunga 100 mm e il PMT a z ~ 151 mm, come il
//    raccordo di /wc/ottica/raccordo true: sbagliato.
// L'acrilico non e' aromatico e non scintilla: i gamma fanno luce solo col Cherenkov (acqua e acrilico).
//
// Materiali coi nomi "WC_Lastra..." (non G4_PLEXIGLASS, che e' il cladding delle fibre e il tubo del raccordo, ne'
// G4_PLASTIC_SC_VINYLTOLUENE, lo scintillatore dei pannelli). Con /wc/lastra/materiale bc480 | bc484 la lastra e' un WLS
// in PVT di Luxium (n 1.58 / 1.59), di serie acrilico col bis-MSB.
#include "SingleModuleDetector.hh"
#include "DestinoFotoni.hh"

#include "G4NistManager.hh"
#include "G4Material.hh"
#include "G4Element.hh"
#include "G4MaterialPropertiesTable.hh"
#include "G4Box.hh"
#include "G4Tubs.hh"
#include "G4TessellatedSolid.hh"
#include "G4GenericTrap.hh"
#include "G4TwoVector.hh"
#include "G4TriangularFacet.hh"
#include "G4QuadrangularFacet.hh"
#include "G4LogicalVolume.hh"
#include "G4PVPlacement.hh"
#include "G4Transform3D.hh"
#include "G4VisAttributes.hh"
#include "G4OpticalSurface.hh"
#include "G4LogicalBorderSurface.hh"
#include "G4SystemOfUnits.hh"
#include "G4PhysicalConstants.hh"
#include "G4Exception.hh"
#include "G4ios.hh"

#include <algorithm>
#include <cmath>
#include <array>
#include <vector>

namespace {
// Materiali delle lastre: tutti col prefisso "WC_Lastra" (CatenaOttica e SteppingAction riconoscono cosi' lastre,
// rastremature e bacchette). PMMA C5H8O2 1.19 g/cm3; PVT (viniltoluene) C9H10 1.03 g/cm3. Non i NIST: il PVT NIST
// (G4_PLASTIC_SC_VINYLTOLUENE) e' lo scintillatore dei pannelli e il PMMA NIST e' il cladding delle fibre.
G4Material* Plastica(const G4String& nome, G4bool pvt) {
  if (G4Material* m = G4Material::GetMaterial(nome, false)) return m;
  G4NistManager* nist = G4NistManager::Instance();
  G4Material* m = new G4Material(nome, (pvt ? 1.03 : 1.19)*g/cm3, pvt ? 2 : 3);
  m->AddElement(nist->FindOrBuildElement("C"), pvt ? 9 : 5);
  m->AddElement(nist->FindOrBuildElement("H"), pvt ? 10 : 8);
  if (!pvt) m->AddElement(nist->FindOrBuildElement("O"), 2);
  return m;
}

G4double EnergiaDa(G4double lambda_nm) { return h_Planck * c_light / (lambda_nm * nm); }

// Indice di rifrazione. PMMA: curva di dispersione di letteratura (~1.49 a 590 nm), da 800 a 300 nm. PVT dei WLS di
// Luxium: il valore del datasheet, costante (1.58 BC-480 dalla pagina, 1.59 BC-484 dal datasheet).
void AggiungiRindex(G4MaterialPropertiesTable* mpt, G4double nCostante = 0) {
  const G4double lam[] = {800, 700, 600, 500, 450, 400, 350, 300};
  const G4double n[]   = {1.487, 1.489, 1.492, 1.496, 1.499, 1.505, 1.514, 1.530};
  const G4int k = 8;
  G4double e[k], v[k];
  for (G4int i = 0; i < k; ++i) { e[i] = EnergiaDa(lam[i]); v[i] = nCostante > 0 ? nCostante : n[i]; }
  mpt->AddProperty("RINDEX", e, v, k);
}

// Assorbimento della matrice (non del colorante). "uvt": acrilico trasparente all'UV (3 m da 800 a 300 nm, come il
// BC-800); "pmma": PMMA normale con l'assorbitore UV (come il BC-802: taglio a ~385 nm) per la bacchetta; "pvt": i WLS
// di Luxium, lunghezza d'attenuazione 3.5 m (BC-484; per il BC-480 non e' data).
void AggiungiAssorbimento(G4MaterialPropertiesTable* mpt, const G4String& tipo) {
  const G4double lam[] = {800, 420, 410, 400, 390, 380, 370, 360, 300};
  const G4double uvt[] = {3000, 3000, 3000, 3000, 3000, 3000, 3000, 3000, 3000};   // mm
  const G4double pmma[] = {3000, 3000, 1500, 500, 100, 10, 1, 0.1, 0.1};           // mm
  const G4int k = 9;
  G4double e[k], v[k];
  for (G4int i = 0; i < k; ++i)
    v[i] = (tipo == "pmma" ? pmma[i] : tipo == "pvt" ? 3500. : uvt[i]) * mm, e[i] = EnergiaDa(lam[i]);
  mpt->AddProperty("ABSLENGTH", e, v, k);
}

// Spettri del colorante WLS: assorbimento (lunghezze d'onda decrescenti, ampiezza relativa al picco; lunghezza =
// picco / ampiezza; sotto la prima lunghezza d'onda della tabella niente, 1000 km: con Geant4 11.4 un fotone assorbito
// sotto il minimo dello spettro di emissione ferma il programma, G4OpWLS WSL01) ed emissione (per unita' di lunghezza
// d'onda, decrescenti; Geant4 campiona in energia: dN/dE = dN/dlambda * lambda^2 / hc, come in FiberWLS.cc).
struct SpettroWLS {
  std::vector<G4double> la, aa, le, ae;
  G4double resa, tau;
};

// bis-MSB nell'acrilico (forme di letteratura del bis-MSB in soluzione, approssimate): assorbe 300-410 nm, picco ~350,
// emette 385-560 nm, picco 420; resa ~0.9, 1.5 ns.
const SpettroWLS kBisMSB = {
  {415, 410, 405, 400, 395, 390, 380, 370, 360, 350, 340, 330, 320, 310, 300},
  {0.0, 0.002, 0.008, 0.025, 0.06, 0.13, 0.36, 0.66, 0.90, 1.00, 0.94, 0.76, 0.55, 0.38, 0.28},
  {560, 550, 540, 530, 520, 510, 500, 490, 480, 470, 460, 450, 445, 440, 435, 430, 425, 420, 415, 410, 405, 400, 395, 390, 385},
  {0.0, 0.005, 0.010, 0.017, 0.028, 0.045, 0.07, 0.11, 0.17, 0.27, 0.40, 0.57, 0.66, 0.75, 0.83, 0.90, 0.96, 1.00, 0.99,
   0.93, 0.82, 0.60, 0.25, 0.05, 0.0},
  0.90, 1.5 * ns};

// BC-484 (Luxium, datasheet "BC-482A and BC-484 Wavelength Shifter Bars", figura digitalizzata a occhio il 2026-12-04):
// assorbimento ~310-418 nm, picco a 376 nm (e = 54000), spalle a ~360 e ~398 nm; emissione 405-580 nm, picco 428-430;
// decadimento 3 ns. Resa quantica non data: 0.9 come il bis-MSB.
const SpettroWLS kBC484 = {
  {420, 418, 415, 410, 405, 400, 397, 393, 390, 385, 380, 376, 372, 368, 363, 358, 350, 345, 340, 330, 320, 310},
  {0.0, 0.01, 0.06, 0.25, 0.48, 0.62, 0.62, 0.60, 0.62, 0.76, 0.93, 1.00, 0.95, 0.86, 0.82, 0.84, 0.66, 0.57, 0.48, 0.33, 0.20, 0.10},
  {580, 570, 560, 550, 540, 530, 520, 510, 500, 490, 480, 470, 460, 455, 450, 445, 440, 435, 430, 425, 420, 415, 410, 405},
  {0.0, 0.01, 0.02, 0.035, 0.05, 0.08, 0.11, 0.15, 0.20, 0.25, 0.31, 0.39, 0.50, 0.56, 0.58, 0.62, 0.75, 0.90, 1.00, 0.93,
   0.55, 0.20, 0.05, 0.0},
  0.90, 3.0 * ns};

// BC-480 (Luxium, pagina "optical plastic components": "shifts from near UV (300-360 nm) to 425 nm", 2.1 ns). Lo spettro
// non e' pubblicato: assorbimento SUPPOSTO piatto 305-345 nm e nullo da ~380 nm; emissione con la forma del BC-484
// spostata a 425 nm. Resa quantica non data: 0.9.
const SpettroWLS kBC480 = {
  {382, 378, 374, 370, 365, 360, 355, 350, 345, 335, 325, 315, 305, 300},
  {0.0, 0.01, 0.04, 0.10, 0.22, 0.40, 0.62, 0.85, 0.97, 1.00, 1.00, 0.98, 0.95, 0.90},
  {575, 565, 555, 545, 535, 525, 515, 505, 495, 485, 475, 465, 455, 450, 445, 440, 435, 430, 425, 420, 415, 410, 405, 400},
  {0.0, 0.01, 0.02, 0.035, 0.05, 0.08, 0.11, 0.15, 0.20, 0.25, 0.31, 0.39, 0.50, 0.56, 0.58, 0.62, 0.75, 0.90, 1.00, 0.93,
   0.55, 0.20, 0.05, 0.0},
  0.90, 2.1 * ns};

// EJ-286 (Eljen, datasheet "Wavelength shifting plastics EJ-280, EJ-282, EJ-284, EJ-286", rev. lug. 2021, letto il
// 2026-12-04): PVT, n 1.58, assorbimento massimo a 355 nm, emissione massima a 425 nm, 1.2 ns, resa quantica 92%,
// scintillazione ridotta di oltre 100 volte. Lo spettro d'assorbimento del datasheet e' per una lastra da 5 mm ed e'
// saturo (assorbe tutto) da ~300 a ~395 nm: qui la forma che da' quella curva con 0.45 mm al picco (lunghezze 1.0 /
// 1.7 / 3.6 / 9.8 / 100 mm a 390 / 395 / 398 / 400 / 405 nm, come vuole la curva da 5 mm); emissione dalla figura.
// Lunghezza d'attenuazione non data: 3.5 m come il BC-484.
const SpettroWLS kEJ286 = {
  {410, 405, 403, 400, 398, 395, 390, 380, 370, 355, 340, 330, 320, 310, 300},
  {0.0, 0.0045, 0.015, 0.046, 0.125, 0.27, 0.45, 0.60, 0.80, 1.00, 0.90, 0.70, 0.60, 0.45, 0.22},
  {540, 530, 520, 510, 500, 490, 480, 470, 460, 450, 440, 435, 430, 425, 420, 415, 410, 405, 400, 395},
  {0.0, 0.01, 0.02, 0.03, 0.05, 0.08, 0.12, 0.20, 0.30, 0.45, 0.60, 0.72, 0.90, 1.00, 0.97, 0.80, 0.55, 0.25, 0.05, 0.0},
  0.92, 1.2 * ns};

// Scintillazione residua della lastra di PVT (2026-12-05, utente: "Accendi la scintillazione e poi la riscaliamo di 100
// volte"). Emissione con lo spettro di emissione del colorante (l'energia del PVT passa al colorante), un tempo solo,
// 2.1 ns (come l'EJ-200), Birks 0.126 mm/MeV. La resa la da' /wc/lastra/scintillazione (di serie 0): si produce alta
// (10000 fotoni/MeV, un PVT normale) con l'etichetta d'origine 5 e si riscala in analisi (EJ-286: > 100 volte meno).
void AggiungiScintillazione(G4Material* mat, G4MaterialPropertiesTable* mpt, const SpettroWLS& sp, G4double resa) {
  mat->GetIonisation()->SetBirksConstant(0.126 * mm / MeV);
  const size_t ne = sp.le.size();
  std::vector<G4double> ee(ne), ve(ne);
  G4double lmax = sp.le[0], amax = 0;
  for (size_t i = 0; i < ne; ++i) if (sp.ae[i] > amax) { amax = sp.ae[i]; lmax = sp.le[i]; }
  for (size_t i = 0; i < ne; ++i) { ee[i] = EnergiaDa(sp.le[i]); ve[i] = sp.ae[i] * (sp.le[i] / lmax) * (sp.le[i] / lmax); }
  mpt->AddProperty("SCINTILLATIONCOMPONENT1", ee, ve);
  mpt->AddConstProperty("SCINTILLATIONYIELD", resa / MeV);
  mpt->AddConstProperty("RESOLUTIONSCALE", 1.0);
  mpt->AddConstProperty("SCINTILLATIONTIMECONSTANT1", 2.1 * ns);
  mpt->AddConstProperty("SCINTILLATIONYIELD1", 1.0);
}

void AggiungiWLS(G4MaterialPropertiesTable* mpt, const SpettroWLS& sp, G4double picco) {
  const size_t na = sp.la.size(), ne = sp.le.size();
  std::vector<G4double> ea(na + 1), va(na + 1), ee(ne), ve(ne);
  // sotto il bordo d'assorbimento "mai" (1e18 mm): con 1000 km, nella produzione della notte del 5/12 tre processi su 25
  // si sono fermati (G4OpWLS, WSL01: un fotone rosso assorbito sotto il minimo dello spettro d'emissione)
  const G4double mai = 1e18 * mm;
  ea[0] = 1.5 * eV; va[0] = mai;
  for (size_t i = 0; i < na; ++i) { ea[i + 1] = EnergiaDa(sp.la[i]); va[i + 1] = sp.aa[i] > 0 ? picco / sp.aa[i] : mai; }
  mpt->AddProperty("WLSABSLENGTH", ea, va);
  G4double lmax = sp.le[0], amax = 0;
  for (size_t i = 0; i < ne; ++i) if (sp.ae[i] > amax) { amax = sp.ae[i]; lmax = sp.le[i]; }
  for (size_t i = 0; i < ne; ++i) { ee[i] = EnergiaDa(sp.le[i]); ve[i] = sp.ae[i] * (sp.le[i] / lmax) * (sp.le[i] / lmax); }
  mpt->AddProperty("WLSCOMPONENT", ee, ve);
  mpt->AddConstProperty("WLSMEANNUMBERPHOTONS", sp.resa);
  mpt->AddConstProperty("WLSTIMECONSTANT", sp.tau);
}

// Solido "loft" dal rettangolo [xInt, xEst] x [-yMez, yMez] a z0 al cerchio (poligono di 2K lati, inscritto nel
// raggio r) di centro (xc, 0) a z1. Le due facce lunghe del rettangolo vanno alle due meta' del cerchio (lato parete:
// x > xc; lato interno: x < xc), con lo stesso parametro (y = -Y cos(pi k/K) sotto, y = -r cos(pi k/K) sopra): le rigate
// non si incrociano. Le facce corte del rettangolo diventano due triangoli verso i poli del cerchio. Faccette
// orientate verso l'esterno (vertici antiorari visti da fuori).
G4TessellatedSolid* Rastrematura(const G4String& nome, G4double xInt, G4double xEst, G4double yMez, G4double z0,
                                 G4double xc, G4double r, G4double z1, G4int K) {
  auto* s = new G4TessellatedSolid(nome);
  std::vector<G4ThreeVector> R(K + 1), L(K + 1), CR(K + 1), CL(K + 1);
  for (G4int k = 0; k <= K; ++k) {
    const G4double c = std::cos(pi * k / K), sn = std::sin(pi * k / K);
    R[k]  = G4ThreeVector(xEst, -yMez * c, z0);   // faccia verso la parete, y da -Y a +Y
    L[k]  = G4ThreeVector(xInt,  yMez * c, z0);   // faccia interna, y da +Y a -Y
    CR[k] = G4ThreeVector(xc + r * sn, -r * c, z1);   // phi = -90 + 180 k/K
    CL[k] = G4ThreeVector(xc - r * sn,  r * c, z1);   // phi = +90 + 180 k/K
  }
  auto tri = [&](const G4ThreeVector& a, const G4ThreeVector& b, const G4ThreeVector& c) {
    s->AddFacet(new G4TriangularFacet(a, b, c, ABSOLUTE));
  };
  // fianchi
  for (G4int k = 0; k < K; ++k) {
    tri(R[k], R[k + 1], CR[k + 1]); tri(R[k], CR[k + 1], CR[k]);
    tri(L[k], L[k + 1], CL[k + 1]); tri(L[k], CL[k + 1], CL[k]);
  }
  tri(R[K], L[0], CR[K]);   // faccia corta a y = +Y verso il polo (xc, +r)
  tri(L[K], R[0], CL[K]);   // faccia corta a y = -Y verso il polo (xc, -r)
  // base (normale -z): celle fra le due facce lunghe; R[k] e L[K-k] hanno la stessa y
  for (G4int k = 0; k < K; ++k)
    s->AddFacet(new G4QuadrangularFacet(L[K - k], L[K - k - 1], R[k + 1], R[k], ABSOLUTE));
  // cima (normale +z): ventaglio dal centro, vertici in senso antiorario
  std::vector<G4ThreeVector> giro;
  for (G4int k = 0; k <= K; ++k) giro.push_back(CR[k]);
  for (G4int k = 1; k < K; ++k) giro.push_back(CL[k]);
  const G4ThreeVector O(xc, 0, z1);
  for (size_t i = 0; i < giro.size(); ++i) tri(O, giro[i], giro[(i + 1) % giro.size()]);
  s->SetSolidClosed(true);
  return s;
}

// Nastro a sezione rettangolare lungo una sequenza di stazioni (centro c, direzione della larghezza w, normale n alla
// faccia larga): mezze dimensioni a (lungo w) e b (lungo n). Usato dalle fettine a caramella e dalla pila.
struct Stazione { G4ThreeVector c, w, n; };
G4TessellatedSolid* Nastro(const G4String& nome, const std::vector<Stazione>& st, G4double a, G4double b) {
  auto* s = new G4TessellatedSolid(nome);
  std::vector<std::array<G4ThreeVector, 4>> R;
  for (const auto& q : st)
    R.push_back({q.c - a*q.w - b*q.n, q.c + a*q.w - b*q.n, q.c + a*q.w + b*q.n, q.c - a*q.w + b*q.n});
  s->AddFacet(new G4QuadrangularFacet(R[0][0], R[0][3], R[0][2], R[0][1], ABSOLUTE));
  for (size_t j = 0; j + 1 < R.size(); ++j)
    for (G4int k = 0; k < 4; ++k) {
      const G4int k1 = (k + 1) % 4;
      s->AddFacet(new G4TriangularFacet(R[j][k], R[j][k1], R[j + 1][k1], ABSOLUTE));
      s->AddFacet(new G4TriangularFacet(R[j][k], R[j + 1][k1], R[j + 1][k], ABSOLUTE));
    }
  const size_t J = R.size() - 1;
  s->AddFacet(new G4QuadrangularFacet(R[J][0], R[J][1], R[J][2], R[J][3], ABSOLUTE));
  s->SetSolidClosed(true);
  return s;
}
}  // namespace

void SingleModuleDetector::CostruisciEstremita(G4LogicalVolume* logicWorld, G4LogicalVolume* logicWater,
                                               G4VPhysicalVolume* physWater, G4Material* glass,
                                               G4double xPMT, G4double zPMT, G4double waterX, G4double waterY,
                                               G4double waterZ) {
  const G4double gioco = 1.0*mm;                          // dalle pareti, dal fondo e dai fianchi
  const G4double t = fSpessore*mm;
  // altezza della rastrematura / delle fettine; 0 = la massima: con "fondo" le fettine partono subito dopo la curva
  // della lastra, senza tratto verticale (utente, 4/12 sera: "si potrebbe rendere piu' dolce la curvatura se la parte
  // della lastra curvata fosse piu' corta [...] piu' spazio per la torsione")
  const G4double H = fAltRastr > 0 ? fAltRastr*mm
                   : (fPosizione == "fondo" ? waterZ - (-waterZ + gioco + t + fRaggioCurva*mm) : 50.0*mm);
  // vetro del PMT spesso 1 mm centrato a zPMT (come nella single); bacchetta dal pelo dell'acqua al grasso
  const G4double rBac = 4.0*mm, spGrasso = 0.1*mm, rPMT = 4.0*mm;
  const G4double lenBac = (zPMT - 0.5*mm - spGrasso) - waterZ;
  if (fPosizione != "foro" && fPosizione != "parete" && fPosizione != "fondo")
    G4Exception("SingleModuleDetector", "LastraPosizione", FatalException,
                ("/wc/lastra/posizione: foro, parete o fondo, non " + fPosizione).c_str());
  const G4bool sulFondo = (fPosizione == "fondo");
  const G4bool alForo = (fPosizione == "foro" || sulFondo);   // tratto verticale centrato sull'asse del foro
  const G4double xEst = alForo ? xPMT + t/2 : waterX - gioco, xInt = xEst - t, yMez = waterY - gioco;
  // con le fette (/wc/lastra/strisce > 0) la lastra sale fino alla fascia da 0.5 mm al pelo dell'acqua, senza rastrematura
  if (fGuida != "rastrematura" && fGuida != "fascia" && fGuida != "fettine" && fGuida != "pila")
    G4Exception("SingleModuleDetector", "LastraGuida", FatalException,
                ("/wc/lastra/guida: rastrematura, fascia, fettine o pila, non " + fGuida).c_str());
  const G4bool pila = (fGuida == "pila");                                  // strisce impilate senza torsione (10/12)
  const G4bool fettine = (fGuida == "fettine") || pila;                    // guida costruita a pezzi, PMT 18 x 18 mm
  const G4bool fette = !fettine && (fGuida == "fascia" || fStrisce > 0);   // fascia-fotocatodo ideale (prove prova7)
  if (fGuida == "fascia" && fStrisce <= 0)
    G4Exception("SingleModuleDetector", "LastraFascia", FatalException, "/wc/lastra/guida fascia vuole /wc/lastra/strisce > 0");
  const G4double hFascia = 0.5*mm;
  const G4double zFondo = -waterZ + gioco, zRastr = fette ? waterZ - hFascia : waterZ - H, zAlto = waterZ;
  if (lenBac <= 0)
    G4Exception("SingleModuleDetector", "LastraBacchetta", FatalException, "PMT sotto il pelo dell'acqua");
  if (t <= 0 || xEst > waterX - gioco || (!alForo && xInt <= xPMT + rBac))
    G4Exception("SingleModuleDetector", "LastraSpessore", FatalException, "/wc/lastra/spessore fuori dai limiti");
  if ((!fette && H < 5*mm) || zRastr - zFondo < 5*mm)
    G4Exception("SingleModuleDetector", "LastraRastrematura", FatalException,
                "/wc/lastra/altezzaRastrematura fuori dai limiti (5-94 mm)");
  if (fRiflBordi < 0 || fRiflBordi > 1)
    G4Exception("SingleModuleDetector", "LastraRiflettivita", FatalException, "/wc/lastra/riflettivita fra 0 e 1");
  if (fAssPicco <= 0)
    G4Exception("SingleModuleDetector", "LastraAssorbimento", FatalException, "/wc/lastra/assorbimentoPicco deve essere > 0");
  if (fVeloSpecchio != "aria" && fVeloSpecchio != "acqua")
    G4Exception("SingleModuleDetector", "LastraVelo", FatalException,
                ("/wc/lastra/veloSpecchio: aria o acqua, non " + fVeloSpecchio).c_str());
  if (fIncartoStrisce != "specchio" && fIncartoStrisce != "teflon")
    G4Exception("SingleModuleDetector", "LastraIncarto", FatalException,
                ("/wc/lastra/incartoStrisce: specchio o teflon, non " + fIncartoStrisce).c_str());
  if (fIncartoStrisce == "teflon" && (!fRiflettente || fRiflTeflon < 0 || fRiflTeflon > 1))
    G4Exception("SingleModuleDetector", "LastraTeflon", FatalException,
                "/wc/lastra/incartoStrisce teflon vuole /wc/lastra/riflettente true e riflettivitaTeflon fra 0 e 1");
  if (fRugosita < 0 || fRugositaFettine < 0 || fPerditaRifl < 0 || fPerditaRifl >= 1)
    G4Exception("SingleModuleDetector", "LastraSuperfici", FatalException,
                "/wc/lastra/rugosita e rugositaFettine >= 0, perditaRiflessione fra 0 e 1");

  // --- materiali ---
  // lastra (e rastrematura, se WLS): acrilico col bis-MSB, oppure i WLS in PVT di Luxium BC-480 / BC-484 (2026-12-04,
  // utente: "si credo sara' la prossima cosa che testiamo"). Nessuna scintillazione: per il PVT non e' nota.
  if (fMateriale != "acrilico" && fMateriale != "bc480" && fMateriale != "bc484" && fMateriale != "ej286")
    G4Exception("SingleModuleDetector", "LastraMateriale", FatalException,
                ("/wc/lastra/materiale: acrilico, bc480, bc484 o ej286, non " + fMateriale).c_str());
  const G4bool pvt = (fMateriale != "acrilico");
  G4Material* acrWLS = Plastica(pvt ? "WC_LastraPVT_" + fMateriale : G4String("WC_LastraAcrilicoWLS"), pvt);
  G4Material* acrGuida = Plastica("WC_LastraGuidaPMMA", false);
  auto* mptWLS = new G4MaterialPropertiesTable();
  const G4double nLastra = (fMateriale == "bc480" || fMateriale == "ej286") ? 1.58 : fMateriale == "bc484" ? 1.59 : 0.;
  AggiungiRindex(mptWLS, nLastra);
  AggiungiAssorbimento(mptWLS, pvt ? "pvt" : "uvt");
  const SpettroWLS& spWLS = fMateriale == "bc480" ? kBC480 : fMateriale == "bc484" ? kBC484 : fMateriale == "ej286" ? kEJ286 : kBisMSB;
  AggiungiWLS(mptWLS, spWLS, fAssPicco*mm);
  if (fScintLastra > 0) {
    if (!pvt)
      G4Exception("SingleModuleDetector", "LastraScint", FatalException, "/wc/lastra/scintillazione: solo per le lastre di PVT");
    AggiungiScintillazione(acrWLS, mptWLS, spWLS, fScintLastra);
    G4cout << "[lastra] scintillazione della lastra e delle fettine: " << fScintLastra
           << " fotoni/MeV (etichetta d'origine 5, da riscalare in analisi), 2.1 ns, Birks 0.126 mm/MeV" << G4endl;
  }
  acrWLS->SetMaterialPropertiesTable(mptWLS);
  auto* mptGuida = new G4MaterialPropertiesTable();
  AggiungiRindex(mptGuida); AggiungiAssorbimento(mptGuida, "pmma");
  acrGuida->SetMaterialPropertiesTable(mptGuida);
  G4Material* grasso = G4Material::GetMaterial("WC_GrassoOttico", false);
  if (!grasso) {
    G4NistManager* nist = G4NistManager::Instance();
    grasso = new G4Material("WC_GrassoOttico", 1.0*g/cm3, 4);
    grasso->AddElement(nist->FindOrBuildElement("Si"), 1); grasso->AddElement(nist->FindOrBuildElement("O"), 1);
    grasso->AddElement(nist->FindOrBuildElement("C"), 2);  grasso->AddElement(nist->FindOrBuildElement("H"), 6);
    G4double e[] = {1.5*eV, 5.0*eV}, n[] = {1.465, 1.465}, a[] = {1.0*m, 1.0*m};
    auto* mpt = new G4MaterialPropertiesTable();
    mpt->AddProperty("RINDEX", e, n, 2); mpt->AddProperty("ABSLENGTH", e, a, 2);
    grasso->SetMaterialPropertiesTable(mpt);
  }

  G4cout << "[lastra] single_estremita: lastre WLS di " << (pvt ? "PVT " + fMateriale : std::string("acrilico (bis-MSB)"))
         << " " << (sulFondo ? "SUL FONDO (orizzontale, poi curva di raggio " + std::to_string(fRaggioCurva) + " mm e tratto verticale)"
                             : alForo ? std::string("centrate sull'asse del foro") : std::string("sulle pareti corte"))
         << " (tratto verticale: x da " << xInt/mm << " a " << xEst/mm << " mm), spessore " << fSpessore
         << " mm, larghezza 358 mm, rastrematura alta " << fAltRastr << " mm ("
         << (fRastrWLS ? "stesso materiale WLS" : "PMMA normale") << ") su un cilindro da 8 mm a X = +-" << xPMT/mm
         << " mm; assorbimento del WLS al picco " << fAssPicco << " mm; bacchetta di PMMA " << lenBac/mm
         << " mm nel coperchio, grasso, PMT r 4 mm a z = " << zPMT/mm << " mm; bordi e rastrematura "
         << (fRiflettente ? "a specchio, R " + std::to_string(fRiflBordi) : std::string("nudi")) << G4endl;

  auto* visLastra = new G4VisAttributes(G4Colour(0.0, 0.8, 0.8, 0.6));
  visLastra->SetForceSolid(true);
  const G4Transform3D specchio = G4RotateZ3D(180*deg);   // lato -X: (x, y) -> (-x, -y)

  // --- lastra ---
  // "foro" / "parete": lastra verticale dal fondo alla rastrematura. "fondo" (opzione F, 2026-12-04 sera, utente: "la
  // lastra in basso, pero' senza fibre, sempre con la rastrematura per connettersi ai PMT"): lastra orizzontale sul fondo
  // che a ogni estremita' curva in su di 90 gradi (raggio interno /wc/lastra/raggioCurva) in un tratto verticale centrato
  // sull'asse del foro, poi la rastrematura: un solo pezzo letto dai due PMT, come le fibre.
  const G4double Rb = fRaggioCurva*mm;
  const G4double xCurva = xPMT - t/2 - Rb, zCurva = zFondo + t + Rb;     // centro della curva del lato +X
  const G4double zSalita0 = sulFondo ? zCurva : zFondo;                   // base del tratto verticale
  const G4double hSalita = zRastr - zSalita0;
  if (sulFondo && (Rb <= 0 || hSalita < -1e-6*mm || xCurva <= 0))
    G4Exception("SingleModuleDetector", "LastraCurva", FatalException,
                "/wc/lastra/raggioCurva: spessore + raggio della curva non stanno sotto la rastrematura");
  G4VPhysicalVolume* pLastra[2] = {nullptr, nullptr};                     // tratto verticale
  if (hSalita > 1e-3*mm) {
    auto* lLastra = new G4LogicalVolume(new G4Box("Lastra", t/2, yMez, hSalita/2), acrWLS, "LastraLogic");
    lLastra->SetVisAttributes(visLastra);
    const G4Transform3D trLastra = G4Translate3D(xEst - t/2, 0, zSalita0 + hSalita/2);
    pLastra[0] = new G4PVPlacement(trLastra, lLastra, "Lastra_R", logicWater, false, 0, true);
    pLastra[1] = new G4PVPlacement(specchio * trLastra, lLastra, "Lastra_L", logicWater, false, 1, true);
  }
  // curva: tubo con l'asse lungo y (rotazione di -90 gradi attorno a x: z locale -> y, y locale -> -z); phi da 0 a 90
  // gradi va dalla direzione +x (base del tratto verticale) alla -z (fine della lastra orizzontale)
  G4RotationMatrix rotCurva; rotCurva.rotateX(-90*deg);
  const G4Transform3D trCurva(rotCurva, G4ThreeVector(xCurva, 0, zCurva));
  G4VPhysicalVolume* pFondo = nullptr;
  G4VPhysicalVolume* pCurva[2] = {nullptr, nullptr};
  if (sulFondo) {
    auto* lF = new G4LogicalVolume(new G4Box("LastraFondo", xCurva, yMez, t/2), acrWLS, "LastraFondoLogic");
    lF->SetVisAttributes(visLastra);
    pFondo = new G4PVPlacement(G4Translate3D(0, 0, zFondo + t/2), lF, "Lastra_Fondo", logicWater, false, 0, true);
    auto* lC = new G4LogicalVolume(new G4Tubs("LastraCurva", Rb, Rb + t, yMez, 0, 90*deg), acrWLS, "LastraCurvaLogic");
    lC->SetVisAttributes(visLastra);
    pCurva[0] = new G4PVPlacement(trCurva, lC, "Lastra_Curva_R", logicWater, false, 0, true);
    pCurva[1] = new G4PVPlacement(specchio * trCurva, lC, "Lastra_Curva_L", logicWater, false, 1, true);
  }

  // --- rastrematura: dalla cima della lastra al cilindro da 8 mm al pelo dell'acqua, sotto il foro ---
  G4VPhysicalVolume* pRastr[2] = {nullptr, nullptr};
  if (!fette && !fettine) {
    G4TessellatedSolid* sRastr = Rastrematura("Rastrematura", xInt, xEst, yMez, zRastr, xPMT, rBac, zAlto, 16);
    auto* lRastr = new G4LogicalVolume(sRastr, fRastrWLS ? acrWLS : acrGuida, "RastrematuraLogic");
    lRastr->SetVisAttributes(visLastra);
    pRastr[0] = new G4PVPlacement(G4Transform3D(), lRastr, "Rastrematura_R", logicWater, false, 0, true);
    pRastr[1] = new G4PVPlacement(specchio, lRastr, "Rastrematura_L", logicWater, false, 1, true);
  }

  // --- guida a fettine (/wc/lastra/strisce, 2026-12-04 sera; utente: "Guida di luce tagliata a fettine per entrare nella
  // finestra del fotocatodo"). Le strisce non sono costruite: sono guide indipendenti con la sezione della lastra, e la
  // luce che entra in una striscia ci resta. Al loro posto, sul bordo alto del tratto verticale, una FASCIA larga quanto
  // le strisce (N x w, centrata) e alta 0.5 mm, dello stesso indice della lastra ma senza WLS, che fa da fotocatodo
  // (LogicPMT_R/L, PMTSD: ogni fotone che entra e' un arrivo; QE e trasmissione delle strisce in analisi). Il resto del
  // bordo alto e' a specchio (con /wc/lastra/riflettente). Niente bacchetta ne' PMT.
  const G4double bFascia = fette ? std::min(fStrisce*mm, 2*yMez) : 0.;
  if (fette) {
    G4Material* fetta = Plastica("WC_LastraFette_" + fMateriale, pvt);
    auto* mptFetta = new G4MaterialPropertiesTable();
    AggiungiRindex(mptFetta, nLastra); AggiungiAssorbimento(mptFetta, "uvt");
    fetta->SetMaterialPropertiesTable(mptFetta);
    auto* sFascia = new G4Box("FasciaStrisce", t/2, bFascia/2, hFascia/2);
    auto* lFasciaR = new G4LogicalVolume(sFascia, fetta, "LogicPMT_R");
    auto* lFasciaL = new G4LogicalVolume(sFascia, fetta, "LogicPMT_L");
    auto* visF = new G4VisAttributes(G4Colour(0.0, 0.0, 1.0, 0.9));
    visF->SetForceSolid(true);
    lFasciaR->SetVisAttributes(visF); lFasciaL->SetVisAttributes(visF);
    const G4Transform3D trF = G4Translate3D(xEst - t/2, 0, zRastr + hFascia/2);
    new G4PVPlacement(trF, lFasciaR, "PhysPMT_R", logicWater, false, 0, true);
    new G4PVPlacement(specchio * trF, lFasciaL, "PhysPMT_L", logicWater, false, 0, true);
    G4cout << "[lastra] guida a fettine: fascia-fotocatodo larga " << bFascia/mm << " mm sul bordo alto (z = " << zRastr/mm
           << " mm), senza rastrematura, bacchetta e PMT" << G4endl;
  }

  // --- fettine "a caramella" (/wc/lastra/guida fettine; 2026-12-04 sera, utente: "le fettine devono essere attaccate al
  // bordo della lastra e poi mandate al PMT curvandole e ruotandole (tipo caramella) in modo da poterle mettere uno
  // accanto all'altra a formare un quadrato di lato 18mm. se lo spessore della lastra e' di 2 millimetri allora dovranno
  // essere 9 strisce di larghezza 18mm equidistanziate tra loro"). Il PMT e' un H13543 (finestra 18 x 18 mm) allo
  // stesso posto del PMT di oggi, sul coperchio a X = +-440 mm; tutto sta dentro la tanica del WC, nell'altezza H.
  // N = floor(18/t) fettine larghe 18 mm, equidistanziate sul bordo alto (centri a y_i = -Y + (i + 1/2) 2Y/N), dello
  // stesso materiale WLS della lastra, spesse t - 20 micron. Ognuna:
  //  1. sale diritta RUOTANDO di 90 gradi sul proprio asse (la larghezza passa da y a x, lo spessore da x a y);
  //  2. curva di piatto (attorno a x) verso il centro: le fettine di una meta' scorrono in "corsie" orizzontali a quote
  //     distanziate di t e risalgono con curve concentriche (centro (yc, z_top)) fino al posto finale
  //     y_f = (i - (N-1)/2) t; le fettine troppo vicine al centro per una corsia fanno una S (due archi);
  //     quella centrale (N dispari) sale diritta;
  //  3. arrivano al pelo dell'acqua verticali, una accanto all'altra: N t (y) x 18 mm (x) sotto il blocchetto del PMT.
  // Raggi: r_min = max(10 mm, 3 t) per le curve concentriche, R1 = max(10 mm, 3 t) per le curve verso la corsia.
  const G4double aFin = 18.0*mm;
  // larghezza delle fettine (/wc/lastra/larghezzaFettina; 2026-12-04 sera, utente sceglie fettine piu' strette): con
  // 18 / w colonne affiancate in x nel quadrato; le fettine si alternano fra le colonne
  const G4int nCol = std::max(1, (G4int)std::lround(aFin / (fLargFettina*mm)));
  const G4double wF = aFin / nCol;
  G4int nFet = 0;
  std::vector<G4double> yFet;                      // centri delle fettine sul bordo alto (per lo specchio fra le fettine)
  G4double wBase = wF;                             // larghezza delle fettine (o delle strisce) sul bordo alto
  std::vector<G4VPhysicalVolume*> pFet[2];
  if (fettine && !pila) {
    const G4int nPerCol = std::max(1, (G4int)std::floor(aFin / t + 1e-6));
    nFet = nCol * nPerCol;
    const G4double ts = t - 0.02*mm, xPl = xEst - t/2, z0 = zRastr, zTop = zAlto;
    // raggi delle curve delle fettine: /wc/lastra/raggioFettine, 0 = max(10 mm, 3t)
    const G4double rFet = fRaggioFettine > 0 ? fRaggioFettine*mm : std::max(10.0*mm, 3*t);
    const G4double rMin = rFet, R1n = rFet;
    for (G4int i = 0; i < nFet; ++i) yFet.push_back(-yMez + (i + 0.5) * 2*yMez / nFet);
    std::vector<G4double> yFin(nFet), xCol(nFet);
    for (G4int i = 0; i < nFet; ++i) {
      const G4int c = i % nCol, j = i / nCol;               // colonna e posto nella colonna
      yFin[i] = (j - 0.5*(nPerCol - 1)) * t;
      xCol[i] = xPMT + (c - 0.5*(nCol - 1)) * wF;
      if (yFin[i] * yFet[i] < -1e-9)
        G4Exception("SingleModuleDetector", "FettineOrdine", FatalException, "fettine: una fettina dovrebbe passare dall'altra parte");
    }
    // percorso nel piano yz di una fettina della meta' y > 0 (la meta' y < 0 e' lo specchio in y)
    struct Punto { G4double y, z, ty, tz; };
    const G4double yFmax = (0.5*(nPerCol - 1)) * t;
    const G4double yc = yFmax + rMin;
    // quali fettine (y > 0) vanno in corsia: le altre fanno una S
    G4double zsMin = zTop;   // quota piu' bassa d'inizio della prima curva fra le corsie
    for (G4int i = 0; i < nFet; ++i) {
      if (yFet[i] <= 1e-6) continue;
      const G4double R1 = std::min(R1n, yFet[i] - yc);
      if (R1 >= std::max(4.0*mm, 1.5*t)) zsMin = std::min(zsMin, zTop - (yc - std::fabs(yFin[i])) - R1);
    }
    const G4double ltS = zsMin - z0;   // torsione delle fettine a S (e minimo comune)
    if (ltS < 5*mm)
      G4Exception("SingleModuleDetector", "FettineAltezza", FatalException,
                  "fettine: l'altezza della rastrematura non basta per torsione e curve (serve /wc/lastra/altezzaRastrematura piu' grande)");
    auto percorso = [&](G4int i, G4double& lt) {
      std::vector<Punto> p;
      const G4double yi = std::fabs(yFet[i]), yf = std::fabs(yFin[i]);
      auto arco = [&](G4double cy, G4double cz, G4double r, G4double a0, G4double a1, G4double verso) {
        // verso = +1: angolo crescente; tangente = verso * (-sin a, cos a)
        const G4int n = std::max(4, (G4int)std::ceil(std::fabs(a1 - a0) / (7.5*deg)));
        for (G4int k = 1; k <= n; ++k) {
          const G4double a = a0 + (a1 - a0) * k / n;
          p.push_back({cy + r*std::cos(a), cz + r*std::sin(a), -verso*std::sin(a), verso*std::cos(a)});
        }
      };
      if (yi < 1e-6) {                                   // fettina centrale: ruota in basso come le altre, poi diritta
        lt = ltS;
        p.push_back({0., zTop, 0., 1.});
        return p;
      }
      const G4double R1 = std::min(R1n, yi - yc);
      if (R1 >= std::max(4.0*mm, 1.5*t)) {             // corsia
        const G4double r = yc - yf, zh = zTop - r, zs = zh - R1;
        lt = zs - z0;
        arco(yi - R1, zs, R1, 0., 90*deg, +1);          // da verticale a orizzontale verso -y
        if (yi - R1 - yc > 1e-3*mm) p.push_back({yc, zh, -1., 0.});   // corsia (se ha lunghezza)
        arco(yc, zTop, r, -90*deg, -180*deg, -1);       // risalita concentrica fino a (yf, zTop)
      } else {                                           // S: due archi di raggio Rs
        const G4double d = yi - yf, Rs = std::max(R1n, d / 2 + 1e-3*mm);
        const G4double al = std::acos(1 - d / (2*Rs));
        lt = ltS;
        const G4double za = z0 + lt;
        if (za + 2*Rs*std::sin(al) > zTop)
          G4Exception("SingleModuleDetector", "FettineS", FatalException, "fettine: la S non sta nell'altezza disponibile");
        arco(yi - Rs, za, Rs, 0., al, +1);
        const G4double py = yi - Rs + Rs*std::cos(al), pz = za + Rs*std::sin(al);
        const G4double qy = py + Rs*std::cos(al), qz = pz + Rs*std::sin(al);
        // secondo arco: punti Q - Rs (cos b, sin b), b da al a 0, tangente (-sin b, cos b)
        const G4int n = std::max(4, (G4int)std::ceil(al / (7.5*deg)));
        for (G4int k = 1; k <= n; ++k) {
          const G4double b = al * (1. - (G4double)k / n);
          p.push_back({qy - Rs*std::cos(b), qz - Rs*std::sin(b), -std::sin(b), std::cos(b)});
        }
        if (pz + Rs*std::sin(al) < zTop - 1e-3*mm) p.push_back({yf, zTop, 0., 1.});
      }
      return p;
    };
    const G4ThreeVector ex(1, 0, 0), ey(0, 1, 0), ez(0, 0, 1);
    std::vector<G4double> zTors(nFet);               // fine della torsione di ogni fettina (per DestinoFotoni)
    for (G4int i = 0; i < nFet; ++i) {
      G4double lt = 0;
      const std::vector<Punto> p = percorso(i, lt);
      zTors[i] = z0 + lt;
      const G4double sgn = yFet[i] < 0 ? -1. : 1.;
      std::vector<Stazione> st;
      // 1. torsione di 90 gradi salendo diritta da z0 a z0 + lt: w da y a x, n = T x w
      const G4int nt = std::max(8, (G4int)std::ceil(lt / (1.5*mm)));
      for (G4int k = 0; k <= nt; ++k) {
        const G4double f = (G4double)k / nt, ph = 90*deg * f;
        const G4ThreeVector w = std::cos(ph)*ey + std::sin(ph)*ex;
        // mentre ruota la fettina si sposta in x verso la sua colonna (curva morbida, 3f^2 - 2f^3)
        st.push_back({G4ThreeVector(xPl + (xCol[i] - xPl)*f*f*(3 - 2*f), yFet[i], z0 + lt*f), w, ez.cross(w)});
      }
      // 2-3. curve di piatto nel piano yz (w = x, n = T x x)
      for (const Punto& q : p) {
        const G4ThreeVector T(0, sgn*q.ty, q.tz);
        st.push_back({G4ThreeVector(xCol[i], sgn*q.y, q.z), ex, T.cross(ex)});
      }
      auto* lF = new G4LogicalVolume(Nastro("Fetta_" + std::to_string(i), st, wF/2 - 0.01*mm, ts/2), acrWLS,
                                     "FettaLogic_" + std::to_string(i));
      lF->SetVisAttributes(visLastra);
      pFet[0].push_back(new G4PVPlacement(G4Transform3D(), lF, "Lastra_Fetta_" + std::to_string(i) + "_R", logicWater, false, 0, true));
      pFet[1].push_back(new G4PVPlacement(specchio, lF, "Lastra_Fetta_" + std::to_string(i) + "_L", logicWater, false, 1, true));
    }
    DestinoFotoni::RegistraFettine(zTors, yc);
    G4cout << "[lastra] fettine a caramella: " << nFet << " da " << wF/mm << " x " << t/mm << " mm per lato in " << nCol
           << " colonne, equidistanziate sul bordo (passo " << 2*yMez/nFet/mm << " mm), torsione di 90 gradi in " << ltS/mm
           << "-" << (zTop - z0)/mm << " mm, curve di piatto (raggi >= " << std::min(rMin, R1n)/mm << " mm), quadrato "
           << nPerCol*t/mm << " x 18 mm sotto il PMT H13543 sul coperchio" << G4endl;
  }

  // --- guida "a pila" (/wc/lastra/guida pila; 2026-12-10, utente: "mettila nel MC e fai i test che abbiamo fatto questa
  // mattina anche per la pila e confrontiamo i risultati"). N = floor(18/t) strisce larghe 18 mm (la finestra
  // dell'H13543), equidistanziate sul bordo alto (centri y_i = -Y + (i + 1/2) 2Y/N), dello stesso materiale WLS della
  // lastra, spesse t - 20 micron, avvolte nello stesso specchio delle fettine. Ognuna e' un profilo tagliato piatto e
  // piegato solo attorno ad assi paralleli a y: la larghezza resta sempre lungo y, niente torsione.
  //  1. S nello spessore (lungo x) da z0 a z0 + hS (/wc/lastra/altezzaSPila): la striscia va al suo strato x_k della
  //     pila (passo t, centrata sull'asse del PMT);
  //  2. ventaglio nel suo piano (profilo tagliato) da z_v al pelo dell'acqua: il centro va da y_i a 0.
  // Profili 3u^2 - 2u^3 (pendenza nulla agli estremi). /wc/lastra/ventaglioPila sopraS (di serie): z_v = z0 + hS e
  // strato k = i; tutto: z_v = z0 (ventaglio su tutta l'altezza, sovrapposto alla S) e strati alternati (prima le strisce
  // pari, poi le dispari), perche' due strisce vicine sul bordo si avvicinano in y prima che la S le abbia separate in x.
  // In cima N strati da t x 18 mm = il quadrato 18 x 18 sotto il blocchetto. Per DestinoFotoni: "torsione" = la S
  // (z < z0 + hS), "curve e corsie" = |y| > 9 mm sopra la S, "convergenza" = |y| <= 9 mm sopra la S.
  if (pila) {
    const G4bool tutto = (fVentaglioPila == "tutto");
    if (fVentaglioPila != "sopraS" && !tutto)
      G4Exception("SingleModuleDetector", "PilaVentaglio", FatalException,
                  ("/wc/lastra/ventaglioPila: sopraS o tutto, non " + fVentaglioPila).c_str());
    nFet = std::max(1, (G4int)std::floor(aFin / t + 1e-6));
    wBase = aFin;
    const G4double ts = t - 0.02*mm, xPl = xEst - t/2, z0 = zRastr, zTop = zAlto, hS = fAltSPila*mm;
    if (hS < 5*mm || hS > zTop - z0 - 10*mm)
      G4Exception("SingleModuleDetector", "PilaAltezzaS", FatalException,
                  "/wc/lastra/altezzaSPila: almeno 5 mm, e almeno 10 mm sotto il pelo dell'acqua");
    const G4double zv = tutto ? z0 : z0 + hS;
    std::vector<G4double> xStr(nFet);
    for (G4int i = 0; i < nFet; ++i) {
      yFet.push_back(-yMez + (i + 0.5) * 2*yMez / nFet);
      const G4int k = !tutto ? i : (i % 2 == 0 ? i / 2 : (nFet + 1) / 2 + i / 2);
      xStr[i] = xPMT + (k - 0.5*(nFet - 1)) * t;
    }
    auto s3 = [](G4double u) { u = std::min(1.0, std::max(0.0, u)); return u*u*(3 - 2*u); };
    auto d3 = [](G4double u) { return (u <= 0 || u >= 1) ? 0.0 : 6*u*(1 - u); };
    const G4ThreeVector ey(0, 1, 0);
    const G4int nSt = std::max(16, (G4int)std::ceil((zTop - z0) / (0.25*mm)));   // stazioni ogni ~0.25 mm
    for (G4int i = 0; i < nFet; ++i) {
      std::vector<Stazione> st;
      for (G4int k = 0; k <= nSt; ++k) {
        const G4double z = z0 + (zTop - z0) * k / nSt;
        const G4double uS = (z - z0) / hS, uV = (z - zv) / (zTop - zv);
        const G4double x = xPl + (xStr[i] - xPl) * s3(uS), y = yFet[i] * (1 - s3(uV));
        const G4double dx = (xStr[i] - xPl) * d3(uS) / hS, dy = -yFet[i] * d3(uV) / (zTop - zv);
        const G4ThreeVector T = G4ThreeVector(dx, dy, 1).unit();
        // n = T x y (come le fettine, n = T x w: terna (w, n, T) destrorsa, faccette orientate verso l'esterno);
        // la faccia larga contiene sempre la direzione y
        st.push_back({G4ThreeVector(x, y, z), ey, T.cross(ey).unit()});
      }
      auto* lF = new G4LogicalVolume(Nastro("Fetta_" + std::to_string(i), st, aFin/2 - 0.01*mm, ts/2), acrWLS,
                                     "FettaLogic_" + std::to_string(i));
      lF->SetVisAttributes(visLastra);
      pFet[0].push_back(new G4PVPlacement(G4Transform3D(), lF, "Lastra_Fetta_" + std::to_string(i) + "_R", logicWater, false, 0, true));
      pFet[1].push_back(new G4PVPlacement(specchio, lF, "Lastra_Fetta_" + std::to_string(i) + "_L", logicWater, false, 1, true));
    }
    DestinoFotoni::RegistraFettine(std::vector<G4double>(nFet, z0 + hS), aFin/2);
    G4cout << "[lastra] guida a pila: " << nFet << " strisce da " << aFin/mm << " x " << t/mm << " mm per lato (passo "
           << 2*yMez/nFet/mm << " mm), S nello spessore in " << hS/mm << " mm, ventaglio nel piano da z = " << zv/mm
           << " a " << zTop/mm << " mm" << (tutto ? " (su tutta l'altezza, strati alternati)" : " (sopra la S)")
           << ", impilate in " << nFet*t/mm << " x 18 mm sotto il PMT H13543 sul coperchio" << G4endl;
  }

  // --- specchio su bordi e rastrematura (/wc/lastra/riflettente) ---
  if (fRiflettente) {
    // velo fra plastica e specchio: aria (di serie) o acqua (/wc/lastra/veloSpecchio acqua, avvolgimento bagnato, 2026-12-10)
    const G4double nVelo = (fVeloSpecchio == "acqua") ? 1.333 : 1.0;
    G4double eS[] = {1.5*eV, 5.0*eV}, rS[] = {fRiflBordi, fRiflBordi}, nAria[] = {nVelo, nVelo}, uno[] = {1.0, 1.0}, zero[] = {0.0, 0.0};
    // dall'acrilico: velo d'aria e poi lo specchio (polishedbackpainted). Con il modello unified una finitura diversa da
    // polished passa per la scelta del tipo di riflessione: tutto spike (speculare), se no sarebbe lambertiana.
    auto* dentro = new G4OpticalSurface("SpecchioLastraDentro", unified, polishedbackpainted, dielectric_dielectric, 0.);
    auto* mptD = new G4MaterialPropertiesTable();
    mptD->AddProperty("RINDEX", eS, nAria, 2); mptD->AddProperty("REFLECTIVITY", eS, rS, 2);
    mptD->AddProperty("SPECULARSPIKECONSTANT", eS, uno, 2); mptD->AddProperty("SPECULARLOBECONSTANT", eS, zero, 2);
    mptD->AddProperty("BACKSCATTERCONSTANT", eS, zero, 2);
    dentro->SetMaterialPropertiesTable(mptD);
    // dall'acqua: specchio opaco
    auto* fuori = new G4OpticalSurface("SpecchioLastraFuori", unified, polished, dielectric_metal);
    auto* mptF = new G4MaterialPropertiesTable();
    mptF->AddProperty("REFLECTIVITY", eS, rS, 2);
    fuori->SetMaterialPropertiesTable(mptF);
    // bordi della lastra: volumi d'aria da 0.1 mm, con lo specchio verso la lastra e verso l'acqua
    G4Material* aria = G4NistManager::Instance()->FindOrBuildMaterial("G4_AIR");
    const G4double sp = 0.1*mm;
    auto* visBordo = new G4VisAttributes(G4Colour(0.5, 0.5, 0.5, 1.0));
    visBordo->SetForceSolid(true);
    auto specchia = [&](G4LogicalVolume* lb, const G4Transform3D& tr, const G4String& nome, G4VPhysicalVolume* pezzo,
                        G4int copia) {
      lb->SetVisAttributes(visBordo);
      G4VPhysicalVolume* pb = new G4PVPlacement(tr, lb, nome, logicWater, false, copia, true);
      new G4LogicalBorderSurface(nome + "Dentro", pezzo, pb, dentro);
      new G4LogicalBorderSurface(nome + "Fuori", physWater, pb, fuori);
    };
    // fianchi (y = +-) del tratto verticale, e il suo bordo basso se non c'e' la curva
    if (hSalita > 1e-3*mm) {
      auto* lFianco = new G4LogicalVolume(new G4Box("BordoFianco", t/2, sp/2, hSalita/2), aria, "BordoFiancoLogic");
      for (G4int lato = 0; lato < 2; ++lato)
        for (G4int sg = -1; sg <= 1; sg += 2) {
          const G4Transform3D tr = G4Translate3D(xEst - t/2, sg*(yMez + sp/2), zSalita0 + hSalita/2);
          specchia(lFianco, lato ? specchio * tr : tr,
                   G4String("BordoLastraFianco") + (sg > 0 ? "P" : "M") + (lato ? "_L" : "_R"), pLastra[lato], lato);
        }
      if (!sulFondo) {
        auto* lBasso = new G4LogicalVolume(new G4Box("BordoFondo", t/2, yMez, sp/2), aria, "BordoFondoLogic");
        for (G4int lato = 0; lato < 2; ++lato) {
          const G4Transform3D tr = G4Translate3D(xEst - t/2, 0, zFondo - sp/2);
          specchia(lBasso, lato ? specchio * tr : tr, G4String("BordoLastraFondo") + (lato ? "_L" : "_R"), pLastra[lato], lato);
        }
      }
    }
    if (sulFondo) {
      // fianchi della lastra orizzontale e delle due curve
      auto* lFF = new G4LogicalVolume(new G4Box("BordoOrizzFianco", xCurva, sp/2, t/2), aria, "BordoOrizzFiancoLogic");
      for (G4int sg = -1; sg <= 1; sg += 2)
        specchia(lFF, G4Translate3D(0, sg*(yMez + sp/2), zFondo + t/2),
                 G4String("BordoLastraOrizzFianco") + (sg > 0 ? "P" : "M"), pFondo, 0);
      auto* lCF = new G4LogicalVolume(new G4Tubs("BordoCurva", Rb, Rb + t, sp/2, 0, 90*deg), aria, "BordoCurvaLogic");
      for (G4int lato = 0; lato < 2; ++lato)
        for (G4int sg = -1; sg <= 1; sg += 2) {
          const G4Transform3D tr(rotCurva, G4ThreeVector(xCurva, sg*(yMez + sp/2), zCurva));
          specchia(lCF, lato ? specchio * tr : tr,
                   G4String("BordoLastraCurva") + (sg > 0 ? "P" : "M") + (lato ? "_L" : "_R"), pCurva[lato], lato);
        }
    }
    // bordo alto fra le fettine (equidistanziate): un tratto di specchio in ogni spazio libero, 0.05 mm dalle fettine
    if (fettine) {
      std::vector<std::pair<G4double, G4double>> tratti;
      G4double y0 = -yMez;
      for (G4double yi : yFet) { tratti.push_back({y0, yi - wBase/2 - 0.05*mm}); y0 = yi + wBase/2 + 0.05*mm; }
      tratti.push_back({y0, yMez});
      for (size_t k = 0; k < tratti.size(); ++k) {
        const G4double wb = tratti[k].second - tratti[k].first;
        if (wb < 0.01*mm) continue;
        auto* lA = new G4LogicalVolume(new G4Box("BordoAlto_" + std::to_string(k), t/2, wb/2, sp/2), aria,
                                       "BordoAltoLogic_" + std::to_string(k));
        for (G4int lato = 0; lato < 2; ++lato) {
          const G4Transform3D tr = G4Translate3D(xEst - t/2, 0.5*(tratti[k].first + tratti[k].second), zRastr + sp/2);
          specchia(lA, lato ? specchio * tr : tr, "BordoLastraAlto_" + std::to_string(k) + (lato ? "_L" : "_R"),
                   pLastra[lato] ? pLastra[lato] : pCurva[lato], lato);
        }
      }
    }
    // bordo alto fuori dalla fascia
    const G4double bAlto = bFascia;
    if (fette && bAlto < 2*yMez - 1e-3*mm) {
      const G4double wb = yMez - bAlto/2;
      auto* lAlto = new G4LogicalVolume(new G4Box("BordoAlto", t/2, wb/2, sp/2), aria, "BordoAltoLogic");
      for (G4int lato = 0; lato < 2; ++lato)
        for (G4int sg = -1; sg <= 1; sg += 2) {
          const G4Transform3D tr = G4Translate3D(xEst - t/2, sg*(bAlto/2 + wb/2), zRastr + sp/2);
          specchia(lAlto, lato ? specchio * tr : tr, G4String("BordoLastraAlto") + (sg > 0 ? "P" : "M") + (lato ? "_L" : "_R"),
                   pLastra[lato] ? pLastra[lato] : pCurva[lato], lato);
        }
    }
    // fettine: tutto il contorno verso l'acqua (la base tocca la lastra o l'altro tratto, la cima il blocchetto).
    // Con /wc/lastra/rugositaFettine (2026-12-10) le facce sono ruvide: groundbackpainted, che in Geant4 rende anche lo
    // specchio lambertiano (caso pessimistico, vedi il comando)
    G4OpticalSurface* dentroFet = dentro;
    if (fettine && fRugositaFettine > 0) {
      dentroFet = new G4OpticalSurface("SpecchioFettineDentro", unified, groundbackpainted, dielectric_dielectric,
                                       fRugositaFettine*deg);
      auto* mptDF = new G4MaterialPropertiesTable();
      mptDF->AddProperty("RINDEX", eS, nAria, 2); mptDF->AddProperty("REFLECTIVITY", eS, rS, 2);
      mptDF->AddProperty("SPECULARLOBECONSTANT", eS, uno, 2); mptDF->AddProperty("SPECULARSPIKECONSTANT", eS, zero, 2);
      mptDF->AddProperty("BACKSCATTERCONSTANT", eS, zero, 2);
      dentroFet->SetMaterialPropertiesTable(mptDF);
      G4cout << "[lastra] fettine ruvide: sigma_alpha " << fRugositaFettine << " gradi, specchio lambertiano" << G4endl;
    }
    // incarto di Teflon delle strisce (/wc/lastra/incartoStrisce teflon; 2026-12-10, utente: "procedi con il teflon"):
    // lo stesso velo (aria o acqua) fra plastica e incarto, ma l'incarto e' un diffusore lambertiano con R =
    // /wc/lastra/riflettivitaTeflon. groundbackpainted: in Geant4 la riflessione sull'incarto (backpaint) e' lambertiana;
    // sigma_alpha = rugositaFettine (0 = facce lisce, e allora la riflessione totale sulla faccia resta speculare: tutto
    // spike). Dall'acqua l'incarto e' Teflon bianco: groundfrontpainted, lambertiano con la stessa R.
    G4OpticalSurface* fuoriFet = fuori;
    if (fettine && fIncartoStrisce == "teflon") {
      G4double rT[] = {fRiflTeflon, fRiflTeflon};
      dentroFet = new G4OpticalSurface("TeflonStrisceDentro", unified, groundbackpainted, dielectric_dielectric,
                                       fRugositaFettine*deg);
      auto* mptT = new G4MaterialPropertiesTable();
      mptT->AddProperty("RINDEX", eS, nAria, 2); mptT->AddProperty("REFLECTIVITY", eS, rT, 2);
      mptT->AddProperty("SPECULARLOBECONSTANT", eS, fRugositaFettine > 0 ? uno : zero, 2);
      mptT->AddProperty("SPECULARSPIKECONSTANT", eS, fRugositaFettine > 0 ? zero : uno, 2);
      mptT->AddProperty("BACKSCATTERCONSTANT", eS, zero, 2);
      dentroFet->SetMaterialPropertiesTable(mptT);
      fuoriFet = new G4OpticalSurface("TeflonStrisceFuori", unified, groundfrontpainted, dielectric_dielectric);
      auto* mptTF = new G4MaterialPropertiesTable();
      mptTF->AddProperty("REFLECTIVITY", eS, rT, 2);
      fuoriFet->SetMaterialPropertiesTable(mptTF);
      G4cout << "[lastra] strisce incartate nel Teflon: diffusore lambertiano R " << fRiflTeflon << " dietro il velo ("
             << fVeloSpecchio << "), facce " << (fRugositaFettine > 0 ? "ruvide" : "lisce") << G4endl;
    }
    if (fVeloSpecchio != "aria") G4cout << "[lastra] velo sotto lo specchio: " << fVeloSpecchio << " (n " << nVelo << ")" << G4endl;
    for (G4int lato = 0; lato < 2; ++lato)
      for (size_t k = 0; k < pFet[lato].size(); ++k) {
        new G4LogicalBorderSurface(pFet[lato][k]->GetName() + "Dentro", pFet[lato][k], physWater, dentroFet);
        new G4LogicalBorderSurface(pFet[lato][k]->GetName() + "Fuori", physWater, pFet[lato][k], fuoriFet);
      }
    // fianchi della rastrematura (tutto il contorno verso l'acqua: la base tocca la lastra, la cima la bacchetta)
    for (G4int lato = 0; lato < 2 && !fette && !fettine; ++lato) {
      const G4String suff = lato ? "_L" : "_R";
      new G4LogicalBorderSurface("RastrematuraDentro" + suff, pRastr[lato], physWater, dentro);
      new G4LogicalBorderSurface("RastrematuraFuori" + suff, physWater, pRastr[lato], fuori);
    }
  }

  // --- facce nude verso l'acqua: rugosita' e perdita a ogni urto (/wc/lastra/rugosita, perditaRiflessione; 2026-12-10,
  // bilancio della guida). Senza i due comandi nessuna superficie: le facce restano lisce e perfette come prima.
  if (fRugosita > 0 || fPerditaRifl > 0) {
    auto* facce = new G4OpticalSurface("FacceLastraAcqua", unified, fRugosita > 0 ? ground : polished,
                                       dielectric_dielectric, fRugosita*deg);
    G4double eF[] = {1.5*eV, 5.0*eV}, rF[] = {1.0 - fPerditaRifl, 1.0 - fPerditaRifl}, unoF[] = {1.0, 1.0},
             zeroF[] = {0.0, 0.0};
    auto* mptFa = new G4MaterialPropertiesTable();
    // REFLECTIVITY < 1 su una superficie dielettrica: assorbito con probabilita' 1 - R a ogni urto, se no Fresnel o
    // riflessione totale; riflessioni sulla microfaccetta (lobo speculare), non lambertiane
    mptFa->AddProperty("REFLECTIVITY", eF, rF, 2);
    mptFa->AddProperty("SPECULARLOBECONSTANT", eF, unoF, 2); mptFa->AddProperty("SPECULARSPIKECONSTANT", eF, zeroF, 2);
    mptFa->AddProperty("BACKSCATTERCONSTANT", eF, zeroF, 2);
    facce->SetMaterialPropertiesTable(mptFa);
    std::vector<G4VPhysicalVolume*> nude = {pLastra[0], pLastra[1], pFondo, pCurva[0], pCurva[1]};
    if (!fRiflettente)
      for (G4int lato = 0; lato < 2; ++lato) {
        nude.push_back(pRastr[lato]);
        nude.insert(nude.end(), pFet[lato].begin(), pFet[lato].end());
      }
    G4int nb = 0;
    for (G4VPhysicalVolume* pv : nude) {
      if (!pv) continue;
      new G4LogicalBorderSurface("FacceDentro_" + pv->GetName(), pv, physWater, facce);
      new G4LogicalBorderSurface("FacceFuori_" + pv->GetName(), physWater, pv, facce);
      ++nb;
    }
    G4cout << "[lastra] facce nude verso l'acqua (" << nb << " volumi): rugosita' " << fRugosita
           << " gradi, perdita a ogni urto " << fPerditaRifl << G4endl;
  }

  if (fette) return;   // il fotocatodo e' la fascia delle fettine

  if (fettine) {
    // blocchetto 18 x 18 mm di PVT senza WLS nel foro quadrato del coperchio, grasso, vetro del PMT 18 x 18 x 1 mm
    G4Material* fetta = Plastica("WC_LastraFette_" + fMateriale, pvt);
    if (!fetta->GetMaterialPropertiesTable()) {
      auto* mptFetta = new G4MaterialPropertiesTable();
      AggiungiRindex(mptFetta, nLastra); AggiungiAssorbimento(mptFetta, "uvt");
      fetta->SetMaterialPropertiesTable(mptFetta);
    }
    const G4double lenBlo = (zPMT - 0.5*mm - spGrasso) - waterZ;
    auto* lBlo = new G4LogicalVolume(new G4Box("Blocchetto", aFin/2, aFin/2, lenBlo/2), fetta, "BlocchettoLogic");
    lBlo->SetVisAttributes(visLastra);
    const G4Transform3D trBlo = G4Translate3D(xPMT, 0, waterZ + lenBlo/2);
    new G4PVPlacement(trBlo, lBlo, "Bacchetta_R", logicWorld, false, 0, true);
    new G4PVPlacement(specchio * trBlo, lBlo, "Bacchetta_L", logicWorld, false, 1, true);
    auto* lGr = new G4LogicalVolume(new G4Box("GrassoQ", aFin/2, aFin/2, spGrasso/2), grasso, "GrassoLogic");
    const G4Transform3D trGr = G4Translate3D(xPMT, 0, waterZ + lenBlo + spGrasso/2);
    new G4PVPlacement(trGr, lGr, "Grasso_R", logicWorld, false, 0, true);
    new G4PVPlacement(specchio * trGr, lGr, "Grasso_L", logicWorld, false, 1, true);
    auto* visP = new G4VisAttributes(G4Colour(0.0, 0.0, 1.0, 0.8));
    visP->SetForceSolid(true);
    auto* sPMTq = new G4Box("SolidPMT_H13543", aFin/2, aFin/2, 0.5*mm);
    auto* lPR = new G4LogicalVolume(sPMTq, glass, "LogicPMT_R");
    auto* lPL = new G4LogicalVolume(sPMTq, glass, "LogicPMT_L");
    lPR->SetVisAttributes(visP); lPL->SetVisAttributes(visP);
    new G4PVPlacement(0, G4ThreeVector( xPMT, 0, zPMT), lPR, "PhysPMT_R", logicWorld, false, 0, true);
    new G4PVPlacement(0, G4ThreeVector(-xPMT, 0, zPMT), lPL, "PhysPMT_L", logicWorld, false, 0, true);
    return;
  }

  // --- bacchetta di PMMA nel foro del coperchio, dal pelo dell'acqua al grasso ---
  auto* lBac = new G4LogicalVolume(new G4Tubs("Bacchetta", 0, rBac, lenBac/2, 0, 360*deg), acrGuida, "BacchettaLogic");
  lBac->SetVisAttributes(visLastra);
  const G4Transform3D trBac = G4Translate3D(xPMT, 0, waterZ + lenBac/2);
  new G4PVPlacement(trBac, lBac, "Bacchetta_R", logicWorld, false, 0, true);
  new G4PVPlacement(specchio * trBac, lBac, "Bacchetta_L", logicWorld, false, 1, true);

  // --- grasso e PMT (H10721-210: vetro con r 4 mm, area efficace da 8 mm) ---
  auto* lGrasso = new G4LogicalVolume(new G4Tubs("Grasso", 0, rBac, spGrasso/2, 0, 360*deg), grasso, "GrassoLogic");
  const G4double zGrasso = waterZ + lenBac + spGrasso/2;
  new G4PVPlacement(0, G4ThreeVector( xPMT, 0, zGrasso), lGrasso, "Grasso_R", logicWorld, false, 0, true);
  new G4PVPlacement(0, G4ThreeVector(-xPMT, 0, zGrasso), lGrasso, "Grasso_L", logicWorld, false, 1, true);
  auto* pmtVis = new G4VisAttributes(G4Colour(0.0, 0.0, 1.0, 0.8));
  pmtVis->SetForceSolid(true);
  G4VSolid* sPMT = new G4Tubs("SolidPMT", 0, rPMT, 0.5*mm, 0, 360*deg);
  auto* lPMT_R = new G4LogicalVolume(sPMT, glass, "LogicPMT_R");
  auto* lPMT_L = new G4LogicalVolume(sPMT, glass, "LogicPMT_L");
  lPMT_R->SetVisAttributes(pmtVis);
  lPMT_L->SetVisAttributes(pmtVis);
  new G4PVPlacement(0, G4ThreeVector( xPMT, 0, zPMT), lPMT_R, "PhysPMT_R", logicWorld, false, 0, true);
  new G4PVPlacement(0, G4ThreeVector(-xPMT, 0, zPMT), lPMT_L, "PhysPMT_L", logicWorld, false, 0, true);
}
