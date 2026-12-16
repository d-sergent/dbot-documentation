---
type: guide
title: Déshumidificateur MeacoDry DD8L Pro — Gestion Hygrométrique Buanderie & Atelier (NestWorks C500 / QIDI Plus 4)
subsystem: Outils_de_Travail
status: active
superseded_by: ""
updated: 2026-12-13
depends_on:
  - ../../Manuels/dd8l-pro-8l-manual-fr01.pdf
  - ./cnc/22_Usinage_CNC_C500.md
  - ./cnc/12b_Bibliotheque_C500_Vitesses_Coupe.md
  - ./Etablis/DOSSIER_TECHNIQUE_Supports_Mobiles_C500_QIDI_Plus4_V2.md
  - ./impression_3d/09_Guide_Avance_Impression.md
  - ./impression_3d/11_Prototypage_Mecanique_et_Recuit_Sunlu_E2.md
---

# 💧 Déshumidificateur MeacoDry DD8L Pro — Guide Hygrométrique Buanderie & Atelier

> **Document source constructeur :** [dd8l-pro-8l-manual-fr01.pdf](../../Manuels/dd8l-pro-8l-manual-fr01.pdf) *(Version `FR01`, Meaco DE GmbH — 20 pages FR)*.  
> **Objectif atelier :** Maintenir un climat stable (**`50 %` à `55 % HR`**, tolérance **`45 à 55 % HR`**) dans une pièce de sous-sol partagée entre **buanderie**, **CNC NestWorks C500**, **imprimante 3D QIDI Plus 4** (filaments techniques `PA12-CF`, `PPA-CF`, `PETG-CF`) et **établis en bois massif**, tout en protégeant la roue dessiccante du déshumidificateur et sa garantie de `3 ans`.

---

## 📑 Sommaire

- [**1. Synthèse Atelier & Cibles Hygrométriques (C500, QIDI Plus 4 & Bois)**](#1-synthèse-atelier--cibles-hygrométriques-c500-qidi-plus-4--bois)
  - [1.1 Pourquoi un déshumidificateur à dessiccation en sous-sol](#11-pourquoi-un-déshumidificateur-à-dessiccation-en-sous-sol)
  - [1.2 Matrice des plages cibles par équipement et matériau](#12-matrice-des-plages-cibles-par-équipement-et-matériau)
- [**2. Fiche Technique Officielle (MeacoDry DD8L Pro)**](#2-fiche-technique-officielle-meacodry-dd8l-pro)
  - [2.1 Caractéristiques constructeurs et performances](#21-caractéristiques-constructeurs-et-performances)
  - [2.2 Modes de fonctionnement, régulation et paliers énergétiques](#22-modes-de-fonctionnement-régulation-et-paliers-énergétiques)
- [**3. Installation & Paramétrage Optimal en Buanderie-Atelier**](#3-installation--paramétrage-optimal-en-buanderie-atelier)
  - [3.1 Mise en service obligatoire (range-câble, flotteur et drainage continu)](#31-mise-en-service-obligatoire-range-câble-flotteur-et-drainage-continu)
  - [3.2 Réglages quotidiens vs cycles de séchage du linge](#32-réglages-quotidiens-vs-cycles-de-séchage-du-linge)
  - [3.3 Implantation physique et bilan électrique 16 A](#33-implantation-physique-et-bilan-électrique-16-a)
- [**4. Protection Critique des Machines et du Rotor Dessiccant**](#4-protection-critique-des-machines-et-du-rotor-dessiccant)
  - [4.1 Quand couper le DD8L Pro (MQL, solvants, soufflette et vernis)](#41-quand-couper-le-dd8l-pro-mql-solvants-soufflette-et-vernis)
  - [4.2 Règle des 15 minutes de refroidissement et interdiction des prises connectées](#42-règle-des-15-minutes-de-refroidissement-et-interdiction-des-prises-connectées)
  - [4.3 Protocoles complémentaires pour la C500 et la QIDI Plus 4 (PA12-CF)](#43-protocoles-complémentaires-pour-la-c500-et-la-qidi-plus-4-pa12-cf)
- [**5. Entretien Périodique, Dépannage & Garantie**](#5-entretien-périodique-dépannage--garantie)
  - [5.1 Maintenance préventive (filtre à poussière et réservoir)](#51-maintenance-préventive-filtre-à-poussière-et-réservoir)
  - [5.2 Tableau de diagnostic et codes erreur](#52-tableau-de-diagnostic-et-codes-erreur)
  - [5.3 Conditions de garantie Meaco (3 ans) à respecter impérativement](#53-conditions-de-garantie-meaco-3-ans-à-respecter-impérativement)

---

## 1. Synthèse Atelier & Cibles Hygrométriques (C500, QIDI Plus 4 & Bois)

### 1.1 Pourquoi un déshumidificateur à dessiccation en sous-sol

Contrairement à un déshumidificateur à compresseur classique (qui perd fortement en rendement sous `15 deg C` et givre en cave), le **MeacoDry DD8L Pro** utilise une **roue dessiccante régénérée par chauffage interne**. Il conserve son efficacité d'extraction dans un sous-sol frais de **`+1 deg C` à `+35 deg C`** (fonctionnement nominal jusqu'à `3 deg C`), tout en réchauffant légèrement l'air soufflé — un atout supplémentaire lorsque la buanderie est fraîche ou pendant le séchage du linge.

### 1.2 Matrice des plages cibles par équipement et matériau

| Équipement / Matériau | Plage constructive / tolérance | Consigne atelier optimale | Risque en cas de dérive |
|---|---|---|---|
| **NestWorks C500 (CNC 4 axes)** | Stockage : `5 à 30 deg C`, `<= 70 % HR` ; fonctionnement : `+5 à +40 deg C` hors condensation ([22_Usinage_CNC_C500.md](./cnc/22_Usinage_CNC_C500.md#10-environnement-atelier-contrôle-hygrométrique-meaco-dd8l-pro--protection-anti-corrosion)) | **`50 %` à `55 % HR`** | Oxydation de surface sur table T-slot acier, rails linéaires, vis à billes, pinces `ER11`, mors acier trempé `A2` Datum et condensation sur parties froides lors du séchage de linge |
| **QIDI Plus 4 & Filaments (`PA12-CF`, `PPA-CF`, `PETG-CF`)** | Chambre d'impression fermée ; séchage actif requis (`80–90 deg C` pour `PA12-CF`) ([09_Guide_Avance_Impression.md](./impression_3d/09_Guide_Avance_Impression.md)) | **`45 %` à `55 % HR`** *(ambiant)* + **Qidi Box `60–70 deg C`** | Reprise hydrique accélérée des bobines hors caisson, bullage en buse, perte de cohésion inter-couches et dégradation de la tenue mécanique |
| **Établis Hêtre `36 mm` & Ossature Sapin** | Dilatation transversale `+/- 2 à 4 mm` en sous-sol non régulé ([DOSSIER_TECHNIQUE_Supports_Mobiles_C500_QIDI_Plus4_V2.md](./Etablis/DOSSIER_TECHNIQUE_Supports_Mobiles_C500_QIDI_Plus4_V2.md)) | **`50 %` à `55 % HR`** | Tuilage, fendillement ou gonflement des plateaux en hêtre si l'HR varie brutalement ou descend sous `40 % HR` |
| **Électronique & Sécurité `ESD`** | Électronique C500, QIDI Plus 4, bancs D-Bot `3,3 V / 48 V` | **`>= 45 % HR`** | En dessous de `40 % HR`, augmentation des décharges électrostatiques (`ESD`) et surconsommation électrique inutile |

> [!IMPORTANT]
> **Plage de référence unique à viser :** **`50 % HR`** en réglage de croisière (ou **`55 % HR`** recommandé par Meaco si le sous-sol est très humide et que l'on souhaite espacer les cycles). Ne descendez **pas** sous `40 % HR` en usage permanent.

---

## 2. Fiche Technique Officielle (MeacoDry DD8L Pro)

### 2.1 Caractéristiques constructeurs et performances

Toutes les valeurs ci-dessous proviennent des spécifications officielles du manuel ([dd8l-pro-8l-manual-fr01.pdf](../../Manuels/dd8l-pro-8l-manual-fr01.pdf), p. 19) :

| Paramètre | Spécification officielle Meaco |
|---|---|
| **Technologie** | Déshumidificateur à **dessiccation** (sans gaz réfrigérant ni compresseur) |
| **Dimensions (`H x L x P`)** | `577 x 356 x 230 mm` |
| **Poids net** | `8,7 kg` |
| **Températures de fonctionnement** | **`+1 deg C` à `+35 deg C`** *(normal jusqu'à `3 deg C` ; sous `0 deg C` : ventilation basse et verrouillage automatique jusqu'au retour à `3 deg C`)* |
| **Alimentation électrique** | `220 - 240 V`, `50 Hz` *(prise et rallonge avec **terre obligatoire**)* |
| **Redémarrage automatique (après coupure)** | **Oui** |
| **Capacité du réservoir d'eau** | **`2 L`** *(avec flotteur capteur intégré)* |
| **Drainage continu** | Raccord coudé fourni (rangé sous le couvercle du réservoir), compatible tuyau d'arrosage standard **`Ø 12,5 mm` intérieur** |
| **Taux d'extraction (`20 deg C`, `60 % HR`)** | Vitesse 1 : **`2,12 L/jour`** / Vitesse 2 : **`5,4 L/jour`** / Vitesse 3 : **`7,97 L/jour`** |
| **Débit d'air** | Basse : **`110 m3/h`** / Moyenne : **`150 m3/h`** / Élevée : **`175 m3/h`** |
| **Consommation mesurée (`20 deg C`, `60 % HR`)** | Vitesse 1 : **`231 W`** / Vitesse 2 : **`437 W`** / Vitesse 3 : **`623 W`** *(paliers nominaux `200 / 400 / 600 W` p. 11)* |
| **Niveau sonore** | Basse : **`40 dB`** / Moyenne : **`47 dB`** / Élevée : **`50 dB`** |

### 2.2 Modes de fonctionnement, régulation et paliers énergétiques

* **Hygrostat variable (`Smart Humidity`) :** Démarre par défaut à **`55 % HR`** (icône cœur = cible recommandée `55 %`). Des appuis successifs font défiler : **`40, 45, 50, 55, 60, 65, 70, CO`** (Continu).
* **Logique d'hystérésis (`+/- 2 %`) :**
  * Lorsque l'humidité atteint **`cible - 2 %`**, la chauffe s'arrête.
  * **Toutes les `30 minutes`**, le ventilateur redémarre pour échantillonner l'air ambiant (icône gouttes **vide**).
  * Si l'HR a remonté à **`> cible + 2 %`**, le chauffage se réactive (icône gouttes **pleines**) ; sinon l'appareil retourne en veille pour `30 minutes`.
* **Cycle thermique normal (`4 h` / `30 min`) :** Quel que soit le mode actif, le chauffage fonctionne pendant **`4 heures`**, fait une **pause de `30 minutes`** (ventilateur seul en continu, air soufflé plus frais — comportement **normal**), puis redémarre.
* **Mode `Smart Energy` (`Auto` ou `Manual`) :** En mode `Auto`, ajuste puissance et ventilation selon l'écart entre HR mesurée et HR cible (tableau p. 11) :

| Icône gouttes | Écart vs HR cible (`Smart Energy Auto`) | Puissance nominale (`20 deg C / 60 %` labo) | Vitesse ventilateur |
| :---: | :--- | :---: | :---: |
| `1 goutte` | Écart `< 5 %` par rapport à la cible | `200 W` *(`231 W`)* | **Basse** (`110 m3/h`) |
| `2 gouttes` | Écart entre `6 %` et `20 %` par rapport à la cible | `400 W` *(`437 W`)* | **Moyenne** (`150 m3/h`) |
| `3 gouttes` | Écart `> 20 %` par rapport à la cible | `600 W` *(`623 W`)* | **Haute** (`175 m3/h`) |

* **Mode `CO` (Continu) :** Fonctionne à **`400 W` / vitesse moyenne** par défaut (modifiable en mode manuel) sans tenir compte du taux d'humidité, jusqu'à remplissage du réservoir.
* **Mode `Smart Laundry` (Buanderie / Séchage du linge) :** Fixe une cible à **`35 % HR`**, ventilation **élevée**, volet grand ouvert, pendant **`6 heures`** puis arrêt automatique (pause chauffe à `32 % HR`, reprise à `38 % HR`).
* **Volet (`Louvre`) :** Doit impérativement être ouvert en marche. `4` positions cycliques : **`Étroit`** (oscillation `0–15 deg`), **`Moyen`** (`0–40 deg`), **`Large`** (`0–85 deg`), **`Ouvrir`** (fixe à `85 deg`).
* **Mode Nuit & Verrouillage enfant :**
  * *Mode Nuit* (1 appui court) : réduit la vitesse élevée vers basse, coupe les bips et éteint l'affichage (volet grand ouvert). Double appui pour quitter.
  * *Verrouillage enfant* (appui long **`2 s`**) : bloque toutes les commandes (y compris `ON/OFF`) jusqu'au prochain appui long de `2 s`.
* **Minuteur (`01 à 24 h`) :** Programme un délai d'allumage (`ON` depuis la veille) ou d'extinction (`OFF` en fonctionnement) ; annulation à `00 hrs`.
* **Ioniseur :** Bouton dédié activant/désactivant l'ioniseur d'air (germes, bactéries, spores de moisissure, odeurs, acariens).
* **Appli Meaco (`Wi-Fi`) :** Maintenir le bouton `Smart Laundry` enfoncé **`2 secondes`** (le témoin Wi-Fi clignote `3 min`), puis ajouter l'appareil via le bouton `+` dans l'application Meaco.

---

## 3. Installation & Paramétrage Optimal en Buanderie-Atelier

### 3.1 Mise en service obligatoire (range-câble, flotteur et drainage continu)

1. **Installer le range-câble arrière avant tout allumage :** Insérez le range-câble dans la partie arrière inférieure, **encoche orientée vers le haut** (manuel p. 7). S'il est absent, l'appareil refuse de démarrer et affiche **`CONNECT CABLE TIDY`**. Cette pièce sert de butée anti-surchauffe permettant de placer l'appareil contre un mur sans étouffer l'aspiration arrière.
2. **Ne jamais retirer le flotteur du réservoir :** Le flotteur interne déclenche le capteur de bac plein ; sans lui, le déshumidificateur ne s'allumera pas (p. 14).
3. **Première calibration ambiante (`10 minutes`) :** À la première mise sous tension, ouvrez le volet (`Louvre`) et laissez l'appareil mesurer l'hygrométrie de la pièce pendant `10 minutes` avant de juger l'affichage.
4. **Installer le drainage continu gravitaire (recommandé en buanderie-atelier) :**
   * Le bac interne de **`2 L`** se remplit rapidement lorsque le sous-sol est humide ou lors d'une lessive.
   * Récupérez l'**adaptateur coudé** logé **sous le couvercle du réservoir d'eau** (p. 15).
   * Retirez le réservoir, ouvrez le bouchon/joint noir à l'arrière, enfoncez à fond le raccord coudé puis tournez-le pour le verrouiller, et remettez le réservoir en place.
   * Raccordez un **tuyau d'arrosage standard de diamètre intérieur `12,5 mm`** (non fourni) vers l'évacuation d'eau de la buanderie.
   * **Contrainte absolue :** Le tuyau doit garder une **pente descendante continue sans pliure, ni pincement, ni contre-pente (siphon)** afin que l'eau s'écoule par gravité. Si l'évacuation est légèrement haute, posez le `DD8L Pro` sur un petit socle stable et plan (le manuel autorise un plan de travail solide).

### 3.2 Réglages quotidiens vs cycles de séchage du linge

| Scénario d'usage | Mode & Consigne recommandés | Volet (`Louvre`) | Précautions NestWorks C500 & QIDI Plus 4 |
|---|---|---|---|
| **Veille / Atelier standard (24h/24)** | **`Smart Humidity` = `50 %`** *(ou `55 %`)* + **`Smart Energy` = `Auto`** | `Large` (`0–85 deg`) ou `Ouvrir` (`85 deg`) | Portes/fenêtres extérieures du sous-sol fermées ; capot C500 fermé hors intervention |
| **Séchage de linge (Buanderie active)** | **`Smart Laundry`** (`6 h`, cible `35 %`, arrêt auto) ou `Smart Humidity 50 %` | `Ouvrir` / orienté vers l'étendage | **Capot de la C500 impérativement fermé (`744 mm`)** pour bloquer toute condensation sur la broche et les rails froids ; ne pas diriger le flux chaud humide vers la C500 ni vers des bobines nues |
| **Fin de séchage de linge** | Rebasculer sur **`Smart Humidity` `50–55 %`** *(automatique après `6 h` en `Smart Laundry`)* | `Large` (`0–85 deg`) | Éviter de laisser la pièce descendre durablement sous `45 % HR` (bois + `ESD`) |
| **Absence prolongée / Sous-sol très froid (`1–10 deg C`)** | **`Smart Humidity` = `55 %`** + **Drainage continu** | `Large` (`0–85 deg`) | Laisser les portes intérieures ouvertes si l'on assèche tout le sous-sol, ou fermer la porte de la buanderie pour traiter uniquement cette zone |

### 3.3 Implantation physique et bilan électrique 16 A

* **Placement dans la pièce :** Installez le `DD8L Pro` sur un sol ou socle **plat et stable** côté **buanderie / zone propre**, loin :
  * de l'enceinte d'usinage de la **NestWorks C500** et du poste de débit/perçage (**Evolution R255SMS+**, **Bosch PBD 40**) afin de ne pas aspirer de copeaux d'aluminium ni de poussière fine ;
  * du refoulement d'air chaud / extracteur de la **QIDI Plus 4** (impressions `PA12-CF / ABS / ASA`) ;
  * des gouttes d'eau directes du linge très mouillé.
* **Bilan de puissance cumulée sur circuits `16 A` (`3 680 W` max à `230 V`) :**
  * `Meaco DD8L Pro` : jusqu'à **`623 W`** (`Smart Laundry` / vitesse 3) — `231 W` en maintien lent.
  * `Lave-linge / Sèche-linge` : **`2 000 – 2 500 W`** en phase de chauffe.
  * `NestWorks C500` : broche `800 W` + servos/commande (+ compresseur `MQL`).
  * `QIDI Plus 4` : **`~1 000 W`** lors du préchauffage plateau + chambre `65 deg C`.
  * `Sunlu FilaDryer E2` : séchage/recuit jusqu'à `110 deg C`.
  * **Consigne tableau électrique :** Répartissez le `DD8L Pro` et les machines d'atelier sur des **circuits `16 A` distincts** de la ligne gros électroménager (lave-linge / sèche-linge) afin d'éviter toute disjonction en plein cycle CNC ou d'impression 3D.

---

## 4. Protection Critique des Machines et du Rotor Dessiccant

### 4.1 Quand couper le DD8L Pro (MQL, solvants, soufflette et vernis)

> [!CAUTION]
> **Empoisonnement irréversible de la roue dessiccante**  
> La roue dessiccante microporeuse (silice/zéolite) du `DD8L Pro` n'est protégée que par un simple tamis à poussière. **Les brouillards d'huile, aérosols et vapeurs chimiques saturent et imperméabilisent ses pores de façon définitive** (perte permanente de capacité d'extraction et odeurs persistantes lors de la chauffe de régénération).

**Éteignez impérativement le `DD8L Pro` (en anticipant les `15 minutes` de refroidissement ci-dessous) avant :**
1. Tout usinage aluminium avec lubrification **`MQL` capot ouvert** ou ouverture immédiate du capot après un cycle `MQL`.
2. Tout nettoyage à la **soufflette pneumatique** (remise en suspension de fines d'aluminium, poussière de bois/carbone et brouillard d'huile).
3. Toute utilisation de **solvants ou aérosols** : alcool isopropylique (**`IPA`**), **acétone**, dégraissants, nettoyants freins, colles solvantées.
4. L'application d'**huile plan de travail** ou de **vernis polyuréthane** sur les plateaux en hêtre `36 mm` des établis.

**Reprise :** Après la fin de l'usinage `MQL` (capot fermé), du nettoyage ou de l'usage de solvants, attendez **`10 à 15 minutes`** (et ventilez brièvement la pièce si odeur chimique) avant de relancer le déshumidificateur.

### 4.2 Règle des 15 minutes de refroidissement et interdiction des prises connectées

> [!CAUTION]
> **Double règle constructeur vitale (Sécurité thermique + Garantie)**  
> 1. **Phase `Cooling down` (`15 minutes`) :** Lorsque vous appuyez sur `ON/OFF` pour éteindre l'appareil, le volet s'ouvre complètement et le ventilateur continue de tourner à basse vitesse pendant **`15 minutes`** avec le message *« Cooling down, please do not unplug »* (p. 9–10). **Ne débranchez jamais le câble secteur avant la fin de ce cycle.**  
> 2. **Zéro prise connectée / relais secteur tiers :** La condition de garantie n°8 (p. 20) stipule explicitement : *« L'utilisation d'un dispositif de commutation tiers permettant d'allumer ou d'éteindre le déshumidificateur via le secteur rendra la garantie invalide. »* Une coupure secteur brutale interrompt le refroidissement du bloc chauffant dessiccant. Pour piloter l'appareil à distance ou le programmer, utilisez exclusivement l'**application Meaco Wi-Fi** ou la **minuterie intégrée**.

*Astuce atelier :* Si vous prévoyez un usinage `MQL` ou un nettoyage aux solvants, appuyez sur `ON/OFF` (ou coupez depuis l'appli Meaco) **`15 minutes` avant** de pulvériser quoi que ce soit, afin que le `DD8L Pro` soit totalement refroidi et ventilateur à l'arrêt avant la présence de vapeurs dans l'air.

### 4.3 Protocoles complémentaires pour la C500 et la QIDI Plus 4 (PA12-CF)

Le contrôle ambiant à `50 % HR` par le `DD8L Pro` protège la pièce, mais ne remplace pas les gestes locaux de chaque machine :

* **Sur la NestWorks C500 :**
  * Essuyer systématiquement les copeaux et résidus `MQL` sur la table T-slot acier et les mors acier `A2` de l'étau Datum après usinage.
  * Avant un arrêt prolongé (`> 1 semaine`), appliquer un **film très léger d'huile protectrice** sur la table acier et les mors (en tenant à l'écart le palpeur 3D, les capteurs et les courroies).
  * **Purger régulièrement l'eau de condensation** de la cuve du compresseur d'air `MQL` ([12b_Bibliotheque_C500_Vitesses_Coupe.md](./cnc/12b_Bibliotheque_C500_Vitesses_Coupe.md)).
* **Sur la QIDI Plus 4 & le Sunlu FilaDryer E2 :**
  * Même à `50 % HR`, le **`PA12-CF`** reste fortement hygroscopique : maintenir le séchage préalable à **`80–90 deg C` pendant `8 à 12 h`** dans le **Sunlu E2**, transférer la bobine chaude en **`< 2 min`** dans la **Qidi Box (`60–70 deg C`)**, et conserver un chemin **`100 %` sous tube `PTFE`** jusqu'à l'extrudeur ([09_Guide_Avance_Impression.md](./impression_3d/09_Guide_Avance_Impression.md), [11_Prototypage_Mecanique_et_Recuit_Sunlu_E2.md](./impression_3d/11_Prototypage_Mecanique_et_Recuit_Sunlu_E2.md)).
  * Stocker les bobines hors service en bacs/sacs hermétiques avec sachets de gel de silice régénérables.

---

## 5. Entretien Périodique, Dépannage & Garantie

### 5.1 Maintenance préventive (filtre à poussière et réservoir)

> [!WARNING]
> **Fréquence imposée sous peine d'annulation de garantie :** Le manuel (p. 16) exige de nettoyer le filtre à poussière permanent **au minimum toutes les `2 semaines`** *(un filtre encrassé provoque une surchauffe et peut annuler la garantie)*. En environnement **buanderie (peluches de linge) + atelier**, un contrôle **hebdomadaire** est conseillé.

1. **Débrancher toujours l'appareil** (uniquement après la fin des `15 min` de `Cooling down`) avant tout nettoyage.
2. **Nettoyage du filtre à poussière permanent :**
   * Faites glisser le boîtier du filtre vers la **gauche** pour le sortir (le tamis est intégré au boîtier et ne se démonte pas séparément).
   * Aspirez les peluches/poussières avec l'embout d'un aspirateur, ou lavez à l'eau savonneuse **`<= 40 deg C`**.
   * Rincez et laissez **sécher à `100 %`** avant de réinsérer le filtre.
3. **Nettoyage du réservoir et extérieur :**
   * Chiffon doux sec (ou très légèrement humide si très sale) sur la carrosserie — **jamais de pulvérisation directe**.
   * Retirer le couvercle du réservoir pour nettoyer l'intérieur et vérifier le libre mouvement du flotteur *(ne pas utiliser l'eau collectée pour la consommation ni pour arroser des plantes comestibles)*.
4. **Stockage longue durée :** Vider le réservoir, laisser sécher l'appareil plusieurs jours, enrouler le câble sur le range-câble, nettoyer le filtre et couvrir contre la poussière d'atelier.

### 5.2 Tableau de diagnostic et codes erreur

| Symptôme / Message affiché | Cause probable (Manuel p. 17–18) | Action corrective |
|---|---|---|
| **`CONNECT CABLE TIDY`** | Le range-câble arrière n'est pas en place | Insérer le range-câble à l'arrière bas, encoche vers le haut |
| **`CLEAN FILTER`** / **`C1`** / **`C2`** | Filtre à poussière encrassé ou colmaté | Éteindre (attendre `15 min` de refroidissement), débrancher, aspirer/laver le filtre (`<= 40 deg C`) et sécher |
| **`C3`** | Défaut interne détecté | Contacter le service client Meaco |
| **`ROOM TOO HOT OR TOO COLD`** | Température ambiante hors plage `+1` à `+35 deg C` | Rétablir une température entre `1` et `35 deg C` |
| **Aucune LED / pas de bip sur les touches** | Le **Mode Nuit** est actif | Appuyer **deux fois** sur le bouton `Night Mode` pour quitter |
| **Témoin de déshumidification (gouttes) absent** | Cycle normal de vérification (ou cible atteinte) | Normal : le ventilateur échantillonne toutes les `30 min` |
| **Air soufflé plus frais pendant ~30 min** | Pause thermique périodique toutes les `4 heures` | **Normal** : le chauffage se repose `30 min` pendant que le ventilateur reste actif |
| **Peu ou pas d'eau collectée** | HR ambiante déjà `< 45 % HR`, cible trop haute, filtre sale ou première mise en route | Vérifier que la cible est sous l'HR réelle, nettoyer le filtre, fermer portes/fenêtres extérieures *(prévoir quelques semaines pour assécher un sous-sol humide au démarrage)* |
| **Appareil bruyant** | Sol irrégulier ou filtre encrassé | Poser sur surface plane et rigide (tapis amortisseur fin si résonance sur sol bois) et nettoyer le filtre |

### 5.3 Conditions de garantie Meaco (3 ans) à respecter impérativement

* **Durée :** `3 ans` (pièces et main-d'œuvre, hors filtre, boîtier filtre, raccord de tuyau et dommages d'usure/négligence).
* **Enregistrement :** Enregistrer le produit (numéro de série sur l'étiquette arrière + preuve d'achat originale conservée) sur [eu.meaco.com/fr/pages/registrieren-garantie](https://eu.meaco.com/fr/pages/registrieren-garantie).
* **Contact SAV Meaco DE GmbH :** `kundendienst@meaco.com` / `0911 88080553` / [eu.meaco.com/pages/konkakt](https://eu.meaco.com/pages/konkakt).
* **Causes d'exclusion à éviter en atelier :**
  * Nettoyage du filtre négligé (`> 2 semaines`) ou panne due à la saleté/poussière/produits chimiques ;
  * Utilisation d'une **prise connectée ou minuterie secteur tierce** coupant l'alimentation ;
  * Ouverture ou modification de l'appareil par un tiers non agréé Meaco.
