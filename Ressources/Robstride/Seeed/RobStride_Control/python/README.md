# RobStride Control Python

Implémentation Python de la bibliothèque de contrôle moteur RobStride, offrant une API simple et complète pour le pilotage sur bus CAN.

## Fonctionnalités

- **Contrôle de position en mode MIT** : commande directe haute performance couple/position/vitesse
- **Contrôle en vitesse** : asservissement précis en boucle fermée de vitesse
- **Contrôle temps réel** : fréquence de boucle de 50 à 100 Hz
- **Interface interactive** : interface en ligne de commande conviviale
- **Réglage des paramètres** : ajustement dynamique des gains en temps réel
- **Supervision d'état** : affichage en direct des retours télémétriques du moteur

## Installation

### Prérequis système

- Python 3.8+
- Système Linux avec support SocketCAN
- Interface matérielle CAN

### Installation des dépendances

```bash
# Installer les paquets système
sudo apt-get install python3 python3-pip can-utils

# Cloner le dépôt
git clone https://github.com/tianrking/robstride-control.git
cd robstride-control/python

# Installer les dépendances Python
pip install -r requirements.txt

# Ou via un environnement virtuel
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Démarrage rapide

### Contrôle de position

```bash
# Lancer le contrôle de position en mode MIT (ID moteur 11)
python3 src/position_control.py 11
```

### Contrôle de vitesse

```bash
# Lancer le contrôle en vitesse (ID moteur 11)
python3 src/speed_control.py 11
```

## Utilisation de l'API

### Contrôle de position MIT

```python
from src.position_control import PositionControllerMIT

# Créer le contrôleur
controller = PositionControllerMIT(motor_id=11)

# Connecter le moteur
controller.connect()

# Définir une position cible (en degrés)
controller.set_angle(90.0)

# Ajuster les gains de contrôle
controller.set_kp(30.0)  # Gain proportionnel de position
controller.set_kd(0.5)   # Gain d'amortissement

# Lancer le mode interactif
controller.run_interactive()
```

### Contrôle en vitesse

```python
from src.speed_control import SpeedController

# Créer le contrôleur
controller = SpeedController(motor_id=11)

# Connecter le moteur
controller.connect()

# Définir la vitesse cible (rad/s)
controller.set_velocity(5.0)

# Lancer le mode interactif
controller.run_interactive()
```

## Commandes interactives

### Commandes de contrôle en position

- **Saisie numérique** : définit l'angle cible (en degrés)
  ```text
  90     # Rotation de 90 deg dans le sens horaire
  -45    # Rotation de 45 deg dans le sens antihoraire
  0      # Retour à la position zéro
  ```

- **Ajustement des paramètres** :
  ```text
  kp 30  # Définit le gain de raideur Kp à 30
  kd 0.8 # Définit le gain d'amortissement Kd à 0.8
  ```

- **Commandes spéciales** :
  ```text
  home   # Retour au point zéro
  status # Afficher l'état du moteur
  params # Afficher les paramètres actifs
  quit   # Quitter
  ```

### Commandes de contrôle en vitesse

- **Saisie numérique** : définit la vitesse cible (rad/s)
  ```text
  5.0    # Rotation avant à 5 rad/s
  -3.0   # Rotation arrière à 3 rad/s
  0      # Arrêt
  ```

- **Commandes spéciales** :
  ```text
  stop   # Arrêter le moteur
  status # Afficher l'état du moteur
  quit   # Quitter
  ```

## Modes de contrôle

### Mode MIT (Mode 0)

- Envoi direct des consignes de position, vitesse et couple
- Fréquence de contrôle par défaut : 50 Hz
- Recommandé pour les applications robotiques dynamiques haute performance

### Mode Vitesse (Mode 2)

- Pilotage via le paramètre `VELOCITY_TARGET`
- Fréquence de contrôle : 20 Hz
- Adapté aux applications nécessitant un maintien précis de la vitesse

## Description des paramètres

### Paramètres de contrôle en position

| Paramètre        | Plage       | Description                                 |
|------------------|-------------|---------------------------------------------|
| Kp               | 0-500       | Gain de position, règle la réactivité       |
| Kd               | 0-5         | Gain d'amortissement, supprime les oscillations |
| Limite vitesse   | 0-50 rad/s  | Vitesse angulaire maximale autorisée        |
| Limite couple    | 0-60 Nm     | Couple maximal autorisé                     |

### Paramètres de contrôle en vitesse

| Paramètre        | Plage       | Description                                 |
|------------------|-------------|---------------------------------------------|
| Kp               | 0-500       | Gain proportionnel de boucle de vitesse     |
| Ki               | 0-100       | Gain intégral de boucle de vitesse          |
| Limite vitesse   | 0-50 rad/s  | Vitesse angulaire maximale autorisée        |

## Programmes d'exemple

```bash
# Exemple d'utilisation de base
python3 examples/basic_usage.py 11

# Exemple de contrôle avancé
python3 examples/advanced_control.py 11
```

## Dépannage

### Problèmes fréquents

1. **Moteur introuvable**
   ```bash
   # Vérifier l'interface CAN
   sudo ip link show can0

   # Scanner les identifiants sur le bus CAN
   python3 -c "from robstride_dynamics import RobstrideBus; print(RobstrideBus.scan_channel('can0'))"
   ```

2. **Erreur de permissions**
   ```bash
   # Ajouter l'utilisateur courant au groupe dialout
   sudo usermod -a -G dialout <utilisateur>
   # Redémarrer la session pour appliquer
   ```

3. **Interface CAN non configurée**
   ```bash
   sudo ip link set can0 type can bitrate 1000000
   sudo ip link set up can0
   ```

## Optimisation des performances

### Réglage de la fréquence de boucle

```python
# Ajuster la temporisation dans la boucle de contrôle
time.sleep(0.02)  # 50 Hz (par défaut)
time.sleep(0.01)  # 100 Hz (haute performance)
time.sleep(0.05)  # 20 Hz (faible charge CPU)
```

### Méthode de réglage des gains

1. **Démarrer avec des gains modérés** : `Kp = 10`, `Kd = 0.1`.
2. **Augmenter progressivement `Kp`** jusqu'à obtenir une réponse rapide sans oscillation.
3. **Ajuster `Kd`** pour supprimer le dépassement (overshoot) et le pompage.
4. **Surveiller la température** des enroulements afin d'éviter toute surchauffe.

## Développement

### Lancer les tests

```bash
# Installer pytest
pip install pytest

# Exécuter les tests
pytest tests/
```

### Formatage du code

```bash
# Installer les outils de formatage
pip install black flake8

# Formater et vérifier le code
black src/
flake8 src/
```

## Licence

Licence MIT — voir le fichier [LICENSE](../LICENSE).

## Contribution

Les signalements d'anomalies (Issues) et propositions d'amélioration (Pull Requests) sont les bienvenus.

## Support

- [Documentation principale](../README.md)
- [Signaler un problème](https://github.com/tianrking/robstride-control/issues)
