# 32 — Guide : Configuration ID, Zéro et Limites (Cou RS-05)

> *Document créé Avril 2026 — Complément à la Doc 29 (Montage Cou) et Doc 31 (Debug).*

Ce document détaille la procédure de configuration logicielle des deux moteurs **RobStride RS-05** du cou (Pan & Tilt) pour garantir une communication stable et une sécurité mécanique via des bornes logicielles.

---

## 1. Attribution des IDs CAN (Priorité 1)

Par défaut, tous les moteurs RobStride sortent d'usine avec l'**ID=1**. Pour faire cohabiter les deux moteurs du cou sur le même bus CAN sans collision, ils doivent avoir des IDs uniques.

### Stratégie recommandée
| ID | Fonction | Axe |
| :---: | :--- | :--- |
| **1** | **Pan** | Yaw du cou (rotation gauche/droite) |
| **2** | **Tilt** | Pitch du cou (inclinaison avant/arrière) |

### Procédure de changement (UN moteur à la fois)
**⚠️ IMPORTANT : Ne branchez qu'un seul moteur physiquement au module EL05 pendant cette phase.**

1. Brancher uniquement le moteur **Pan**.
2. Dans MotorStudio → **Detection Devices** → l'ID 1 apparaît.
3. Aller dans les réglages du moteur → Champ **"Motor ID"** (ou CAN ID).
4. Saisir **1** (déjà par défaut, mais permet de valider la procédure).
5. Cliquer **"Save"** ou **"Write to Flash"**.
6. Débrancher Pan, brancher uniquement **Tilt**.
7. Detection Devices → l'ID 1 apparaît (ID d'usine).
8. Changer le Motor ID en **2**.
9. Cliquer **"Save"** ou **"Write to Flash"**.
10. **Test final** : Relier les deux moteurs au bus via un connecteur en T ou en chaine → les deux IDs (1 et 2) doivent apparaître simultanément lors du scan.

---

## 2. Calibration du Zéro Mécanique

Le "Zéro" doit correspondre exactement à la **position neutre** du robot (regard horizontal, tête centrée).

1. Mettre le robot sous tension (Wanptek 24V).
2. Positionner manuellement (moteurs en **Disable**) la tête dans sa position de référence idéale.
3. Dans MotorStudio :
   - Sélectionner ID=1 (Pan) → Bouton **"Set Zero"** → **Save/Write to Flash**.
   - Sélectionner ID=2 (Tilt) → Bouton **"Set Zero"** → **Save/Write to Flash**.
4. Vérifier : en cliquant sur **"Enable"**, le moteur doit rester immobile à cette position (le holding torque s'active sur 0.0 rad).

---

## 3. Définition des Bornes de Rotation (Limits)

Pour éviter que les câbles ne s'arrachent ou que la structure ne vienne buter mécaniquement, nous définissons des limites logicielles à trois niveaux.

### Niveau 1 — Absence de Registres d'Angle Firmware sur RS-05
> [!IMPORTANT]
> Les moteurs FOC RobStride RS-05 ne possèdent **aucun registre EEPROM/Flash pour les limites angulaires** (seuls l'ID, le zéro encodeur et les gains PID sont persistants). Les champs "Min/Max Position" de MotorStudio s'appliquent uniquement aux curseurs de l'interface PC et ne sont pas enregistrés dans la mémoire du moteur.
> **Conséquence** : Le bridage angulaire s'effectue obligatoirement au niveau logiciel (`clamp_pan` et `clamp_tilt` dans Python / ROS2 / URDF).

**Valeurs cibles logicielles (alignées V2 `Option A`) :**
- **Pan (Yaw)** : -65° à +65° (soit -1.134 à +1.134 rad) — *passage câbles lumière arrière `>= 8.0 mm` bord / `14.9-27.0 mm` centre*
- **Tilt (Pitch)** : -25° à +29° méca (soit -0.436 à +0.506 rad, = -13° à +41° optiques avec caméra inclinée `+12°`)

---

### Niveau 2 — Bornes URDF (Soft Limits)
Ces limites doivent être reportées dans le fichier URDF du robot (voir Doc 30) pour que ROS2 puisse planifier des trajectoires valides.

```xml
<!-- Extrait URDF - Joint Pan -->
<joint name="neck_pan" type="revolute">
  <limit lower="-1.134" upper="1.134" effort="5.5" velocity="3.14"/>
</joint>

<!-- Extrait URDF - Joint Tilt -->
<joint name="neck_tilt" type="revolute">
  <limit lower="-0.436" upper="0.506" effort="5.5" velocity="3.14"/>
</joint>
```

---

### Niveau 3 — Butées Mécaniques (Safety)
En dernier recours, des butées physiques doivent être présentes à ±65°..±70° (Pan) et [-25°, +29.5°] (Tilt — butée mécanique naturelle du berceau menton sur le cou en V2). Elles ne doivent jamais être atteintes en fonctionnement normal, mais servent de "fusible" mécanique en cas de défaillance totale de l'électronique.

---

### Niveau 4 — Réglages de Rigidité sous Charge (PID)
Lors des tests en situation réelle avec tous les accessoires montés sur la tête (~2 kg), les gains d'usine par défaut se sont révélés trop souples (effet "ressort mou"), provoquant des saccades d'inertie sur le Pan et des oscillations verticales sur le Tilt. 

Les gains optimisés suivants doivent être injectés dans la RAM des moteurs RS-05 à l'allumage via le contrôleur (ou enregistrés en ROM via MotorStudio) :

| Paramètre | Valeur d'Usine | Valeur Validée (2 kg charge) | Action mécanique |
| :--- | :---: | :---: | :--- |
| **loc_kp** (Position Loop) | 30.0 | **50.0** | Augmente la rigidité de maintien en position et réduit le retard de suivi. |
| **spd_kp** (Speed Loop P) | 1.0 | **3.0** | Triple l'amortissement dynamique pour éliminer les oscillations d'inertie. |
| **spd_ki** (Speed Loop I) | 0.02 | **0.05** | Annule l'erreur statique générée par la gravité (effet de porte-à-faux du Tilt). |
| **limit_spd** (Firmware Limit) | — | **3.0 × vitesse cible** | Évite le conflit d'écrêtage de vitesse provoqué par le jitter de la Jetson. |

---

## 4. Maintenance Post-Flash

> [!CAUTION]
> **Rappel Critique** : Toute mise à jour de firmware (Flash) efface le Zéro et peut réinitialiser l'ID à 1.
> **Toujours suivre cet ordre après un flash :**
> 1. Vérifier/Fixer l'ID
> 2. Calibrer le Zéro
> 3. Ré-écrire les Bornes Min/Max
