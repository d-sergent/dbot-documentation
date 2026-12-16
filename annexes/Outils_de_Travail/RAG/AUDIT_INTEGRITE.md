# 🛡️ Rapport d'Intégrité de la Documentation D-Bot
> **Date de génération** : 2026-12-14 21:34:05
> **Fournisseur demandé** : `auto` (cascade/défaut)
> **Moteur réel utilisé** : `gemini / gemini-3.1-flash-lite x8 [role=audit] | bascules: gemini-3.8-flash->504 DEADLINE`
> **Filtre Bi-Temporel (`Niveau 1 > Niveau 2`)** : `37` Niveau 1 | `26` etudes anterieures ignorees (`t_invalid`) | `1` etudes recentes a consolider

Ce rapport est généré automatiquement via le système **Graph-RAG**.

## 1. Squelette (Masse & Moteurs)
Voici le tableau comparatif de la masse totale et du nombre de moteurs RobStride basés sur les documents de référence disponibles :

| Document Source | Masse Totale (kg) | Nombre de Moteurs RobStride | Niveau de Référence |
| :--- | :---: | :---: | :---: |
| `FINAL_CONSOLIDE_00_Architecture_Centrale.md` | ~38,6 - 38,7 | 27 | Niveau 1 |
| `FINAL_CONSOLIDE_02_Electronique_et_Energie.md` | ~38,7 | 27 | Niveau 1 |
| `STUDY_Electronique_Historique.md` | Non précisé | 24 | Étude (Archive) |

### Analyse des contradictions

1.  **Nombre de moteurs :** Une divergence existe entre le document `STUDY_Electronique_Historique.md` (qui décomptait 24 moteurs) et les documents de Niveau 1 (`FINAL_CONSOLIDE_00` et `FINAL_CONSOLIDE_02`) qui confirment un total de 27 moteurs. Conformément à la règle bi-temporelle (Cas 1), le document `STUDY_Electronique_Historique.md` étant une archive de genèse, cette différence ne constitue pas une incohérence active, les documents de Niveau 1 faisant foi.
2.  **Masse totale :** Les documents de Niveau 1 présentent une légère variation de plage (~38,6 - 38,7 kg vs ~38,7 kg). Bien que ces valeurs soient cohérentes, elles proviennent de sources de Niveau 1 différentes.

**Question :** Souhaitez-vous que je confirme si la valeur de 38,7 kg doit être adoptée comme référence unique pour l'ensemble de la documentation technique afin de supprimer la légère imprécision de la plage 38,6-38,7 kg présente dans le document d'architecture centrale ?

### ### References

- [3] AUDIT_ETUDE_02_Electronique_et_Energie--sec-intro--8575b4.md
- [6] FINAL_CONSOLIDE_02_Electronique_et_Energie--sec-intro--720491.md
- [7] FINAL_CONSOLIDE_00_Architecture_Centrale.md
- [1] AUDIT_ETUDE_02_Electronique_et_Energie--sec-1-verification-des-calculs-cles--fc84e8.md

---

## 2. Cinématique (Moteurs par Axe)
L'analyse de la documentation technique du projet D-Bot, en appliquant la hiérarchie bi-temporelle (Niveau 1 faisant foi sur Niveau 2), révèle les points de cohérence et les divergences suivants concernant la motorisation :

### État de la motorisation par articulation (Sources Niveau 1)

*   **Épaule, Coude, Poignet :** Les documents de Niveau 1, notamment `FINAL_CONSOLIDE_Bras_et_Mains.md`, confirment l'utilisation d'actionneurs RobStride pour les articulations proximales. Le coude est équipé d'un moteur `RS-06` (bien que des mentions historiques de `RS-03` subsistent dans des documents de travail, le Niveau 1 valide le `RS-06`). La supination de l'avant-bras est assurée par un `RS-10P`.
*   **Hanche :** Le robot utilise des moteurs `RS-04` pour le *Hip Pitch* (80 N.m continus / 240 N.m crête).
*   **Cheville :** Les spécifications de câblage (`FINAL_Distribution_Arbre.md`) intègrent désormais les moteurs de cheville avec des sections de câble `16 AWG`, réalignées sur le total de 27 moteurs RobStride.

### Incohérences et points de vigilance

1.  **Divergence sur le modèle de coude :**
    *   **Fichiers sources :** `FINAL_CONSOLIDE_Bras_et_Mains.md` (Niveau 1) vs `STUDY_Electronique_Historique.md` (Niveau 2/Archive).
    *   **Analyse :** Le document `FINAL_CONSOLIDE_Bras_et_Mains.md` spécifie l'usage du `RS-06` pour le coude, tandis que `STUDY_Electronique_Historique.md` mentionne encore le `RS-03`. Conformément à la règle bi-temporelle, le document de Niveau 1 prévaut. Aucune action n'est requise pour cette archive.

2.  **Divergence sur le nombre total de moteurs (Consolidation) :**
    *   **Fichiers sources :** `STUDY_Electronique_Historique.md` (Archive) vs `FINAL_CONSOLIDE_02_Electronique_et_Energie.md` (Niveau 1).
    *   **Analyse :** L'audit a révélé que les métrés de câbles initiaux ne prenaient en compte que 24 moteurs, alors que le robot en compte 27. Le document `FINAL_CONSOLIDE_02` a corrigé cette erreur en réalignant les besoins sur 27 moteurs RobStride. Cette mise à jour est conforme à la réalité physique du robot.

3.  **Contradiction potentielle sur les études de marche (Cas 3) :**
    *   **Fichiers sources :** `STUDY_Etude_Marche_RAG_Open_Source_20261214.md` (Niveau 2, récent) vs `GUIDE_COMPLET_Recherche_Web_Souveraine_SearXNG.md` (Niveau 1, plus ancien).
    *   **Analyse :** L'étude récente du 14 décembre 2026 pourrait contenir des optimisations de paramètres de marche non encore intégrées dans le guide de recherche souveraine.

**Question :** Les nouvelles données de l'étude de marche du 14 décembre 2026 (`STUDY_Etude_Marche_RAG_Open_Source_20261214.md`) doivent-elles être intégrées dans le `GUIDE_COMPLET_Recherche_Web_Souveraine_SearXNG.md` pour mettre à jour les paramètres de contrôle des moteurs de hanche et de cheville ?

### References

- [14] AUDIT_ETUDE_02_Electronique_et_Energie--sec-1-verification-des-calculs-cles--fc84e8.md
- [16] AUDIT_ETUDE_02_Electronique_et_Energie--sec-intro--8575b4.md
- [18] FINAL_CONSOLIDE_Bras_et_Mains--sec-1-vue-d-ensemble-version-actuell--30747b.md
- [2] 05_Audit_et_Integrite.md

---

## 3. Électronique (Bus & Puissance)
Après analyse des documents de référence consolidés (Niveau 1) et des études techniques (Niveau 2) concernant le projet D-Bot, voici l'état de la cohérence pour le bus CAN et l'alimentation :

### 1. Cohérence du Bus CAN
L'architecture a été révisée et alignée le 6 décembre 2026 pour résoudre les problèmes de saturation du bus CAN 2.0B. La configuration actuelle, spécifiée dans `FINAL_CONSOLIDE_02_Electronique_et_Energie.md` et `AUDIT_ETUDE_02_Electronique_et_Energie.md`, répartit les 27 moteurs RobStride sur les 6 bus disponibles (4 bus CAN 2.0B et 2 bus CAN-FD) des deux cartes Teensy 4.1 avec une répartition **4 / 4 / 5 / 6 / 6 / 2**. Cette configuration est validée pour maintenir une charge maximale admissible (70 % typique / 80 % pire cas). Les anciens adaptateurs (CANable, InnoMaker) ont été purgés des documents de Niveau 1 et relégués au rôle d'outils de banc.

### 2. Cohérence de l'Alimentation (Tension Batterie)
Le contrat d'interface pour la batterie 48 V est figé avec une plage de fonctionnement comprise entre **39,0 V et 54,6 V**. L'audit du 6 décembre 2026 a permis de corriger le diviseur de tension ADC du firmware Spresense (pont 15 kΩ / 1 kΩ) pour éliminer les risques de dérive et garantir une coupure sécurisée à 39,0 V. Cette spécification est désormais alignée entre les documents de Niveau 1 (`FINAL_CONSOLIDE_02_Electronique_et_Energie.md`) et les études de correction (`STUDY_Watchdog_Robot.md`).

### Synthèse des points de vigilance
Bien que les documents de Niveau 1 soient désormais alignés, une divergence historique subsistait entre les anciennes études (`STUDY_Electronique_Historique.md`) et les documents consolidés actuels concernant le nombre de moteurs et la topologie. Conformément à la règle bi-temporelle (Niveau 1 faisant foi), les valeurs actuelles des documents `FINAL_CONSOLIDE` prévalent sur les anciennes études.

Aucune contradiction de Niveau 1 vs Niveau 1 n'a été identifiée dans le corpus actuel, les documents ayant été synchronisés lors de la clôture des points bloquants le 6 décembre 2026.

**Question :** Souhaitez-vous que je vérifie l'alignement spécifique des broches de communication entre la Jetson et les Teensy pour confirmer que le protocole COBS + CRC-16 est correctement implémenté sur l'ensemble des 6 bus CAN-FD ?

---

## 4. Perception & IA
Après analyse des documents fournis, voici l'état de la cohérence des spécifications pour les composants demandés :

### 1. Caméra OAK-D Pro, IMU et Jetson Orin Nano
Les spécifications techniques pour ces composants sont cohérentes à travers les documents de Niveau 1 (sources faisant foi) :
*   **Caméra :** L'utilisation de la **Luxonis OAK-D Pro (Fixed Focus)** est confirmée comme standard pour la vision 3D réflexe [5, 9].
*   **IMU :** L'IMU principale utilisée pour le réflexe VOR est le modèle **BMI270** (intégré au cou RS-05) [5].
*   **Jetson Orin Nano :** La plateforme est identifiée comme **Orin Nano 8 Go** [5, 7, 9]. Aucune contradiction n'a été relevée entre les documents de Niveau 1 concernant ces éléments.

### 2. Divergences sur le matériel audio
Une divergence majeure est identifiée concernant l'architecture audio entre les documents de Niveau 1 :

*   **Fichiers sources en contradiction :**
    *   `FINAL_Synthese_Projet.md` [13] (qui définit la roadmap et les acquis).
    *   `49_Streaming_Audio_Barge_In_Nemotron_Kokoro.md` [11] (qui documente la stack expérimentale "D-Bot Next").
    *   `45_Configuration_Audio_ReSpeaker_XVF3800.md` [7] (qui détaille la configuration du système audio).

*   **Analyse de la divergence :**
    Le système audio a évolué d'une configuration initiale (système audio ancien à 8 microphones et casque Jabra) vers une configuration actuelle basée sur le **ReSpeaker** [7]. Cependant, la documentation de la stack "D-Bot Next" [11] introduit une architecture de streaming avancée (Barge-In, Kokoro-ONNX) qui semble coexister avec la documentation de configuration du ReSpeaker sans que le statut de cette transition (expérimentale vs validée) ne soit unifié dans les documents de synthèse de Niveau 1.

**Question :** Souhaitez-vous que la stack audio "D-Bot Next" (streaming et Barge-In) soit officiellement intégrée comme standard de Niveau 1 dans le document `FINAL_Synthese_Projet.md` pour remplacer la configuration ReSpeaker actuelle, ou doit-elle rester documentée comme une branche expérimentale séparée ?

---

