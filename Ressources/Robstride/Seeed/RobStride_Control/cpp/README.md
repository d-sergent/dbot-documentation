# RobStride Control C++

Implémentation C++ de la bibliothèque de contrôle moteur RobStride, conçue pour le pilotage temps réel haute performance sur Linux SocketCAN.

## Fonctionnalités

- **Haute performance** : fréquence de contrôle de 200 Hz et latence inférieure à 1 ms
- **Contrôle bas niveau direct** : implémentation native basée sur Linux SocketCAN
- **Sécurité de typage** : vérification stricte des types et gestion sûre de la mémoire
- **Intégration simple** : système de compilation standard CMake et Makefile
- **Qualité industrielle** : adapté aux boucles d'asservissement critiques en robotique

## Prérequis système

- Système Linux (Ubuntu 18.04+, Debian 10+)
- Compilateur GCC 7+ ou Clang 8+ (C++17)
- CMake 3.12+
- Support SocketCAN dans le noyau Linux

## Installation des dépendances

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install build-essential cmake can-utils

# Ou via la cible Makefile du projet
make install-deps
```

## Compilation

### Via Makefile

```bash
# Compilation standard
make

# Version debug
make debug

# Version release optimisée
make release

# Installation système
sudo make install
```

### Via CMake

```bash
mkdir build && cd build
cmake ..
make -j4

# Installation système optionnelle
sudo make install
```

## Utilisation

### Exemple minimal

```cpp
#include "can_interface.h"
#include "protocol.h"

int main(int argc, char* argv[]) {
    int motor_id = 11;

    // Initialiser l'interface CAN
    CanInterface can;
    if (!can.init("can0")) {
        std::cerr << "Échec d'initialisation CAN" << std::endl;
        return 1;
    }

    // Activer le moteur et basculer en mode MIT
    enable_motor(can.socket(), motor_id);
    set_mode_raw(can.socket(), motor_id, ControlMode::MIT_MODE);

    // Configurer les limites de sécurité
    write_limit(can.socket(), motor_id, ParamID::VELOCITY_LIMIT, 20.0);
    write_limit(can.socket(), motor_id, ParamID::TORQUE_LIMIT, 20.0);

    // Commande de position (90 deg = pi/2 rad)
    double target_pos = M_PI / 2;
    write_operation_frame(can.socket(), motor_id, target_pos, 30.0, 0.5);

    return 0;
}
```

### Compilation et exécution

```bash
# Compiler
make

# Exécuter (nécessite les privilèges réseau CAN ou les capacités CAP_NET_RAW)
sudo ./build/robstride-mit-position 11
```

## Référence API

### Classe CanInterface

```cpp
class CanInterface {
public:
    CanInterface();
    ~CanInterface();

    bool init(const std::string& interface = "can0");
    void close();
    bool send_frame(uint32_t can_id, const uint8_t* data, uint8_t dlc);
    bool read_frame(can_frame* frame, int timeout_ms = 100);
    bool is_ready() const;
};
```

### Fonctions du protocole

```cpp
// Commande moteur
bool enable_motor(int socket, int motor_id);
bool set_mode_raw(int socket, int motor_id, int8_t mode);
bool write_operation_frame(int socket, int motor_id,
                          double pos, double kp, double kd);

// Écriture de paramètres
bool write_limit(int socket, int motor_id, uint16_t param_id, float limit);

// Lecture télémétrique
bool read_operation_frame(int socket);
```

### Constantes du protocole

```cpp
namespace CommType {
    constexpr uint32_t ENABLE = 3;
    constexpr uint32_t OPERATION_CONTROL = 1;
    constexpr uint32_t WRITE_PARAMETER = 18;
}

namespace ControlMode {
    constexpr int8_t MIT_MODE = 0;
    constexpr int8_t POSITION_MODE = 1;
    constexpr int8_t SPEED_MODE = 2;
}
```

## Modes de contrôle

### Mode MIT (Mode 0)

```cpp
// Basculer en mode MIT
set_mode_raw(socket, motor_id, ControlMode::MIT_MODE);

// Envoyer la consigne de position
double position = M_PI / 2;    // 90 deg
double kp = 30.0;              // Gain proportionnel de position
double kd = 0.5;               // Gain d'amortissement

while (running) {
    write_operation_frame(socket, motor_id, position, kp, kd);
    read_operation_frame(socket);  // Vider et décoder la trame de retour CAN

    std::this_thread::sleep_for(std::chrono::milliseconds(20)); // Boucle à 50 Hz
}
```

### Configuration des paramètres

```cpp
// Définir les limites et gains
write_limit(socket, motor_id, ParamID::VELOCITY_LIMIT, 20.0);
write_limit(socket, motor_id, ParamID::TORQUE_LIMIT, 20.0);
write_limit(socket, motor_id, ParamID::POSITION_KP, 30.0);
write_limit(socket, motor_id, ParamID::VELOCITY_KP, 0.5);
```

## Contrôle interactif

Au démarrage, le programme fournit une console interactive :

```text
Console de position MIT (ID : 11)
========================================
Saisir un angle (deg) puis Entrée pour déplacer le moteur
'kp <valeur>' (ex: kp 100) pour ajuster la raideur
'kd <valeur>' (ex: kd 2.0) pour ajuster l'amortissement (anti-oscillation)
'0' ou 'home' pour revenir à la position zéro
'q' pour quitter
Actuel : Kp = 100 | Kd = 2.0
----------------------------------------
[0.0 deg] >> 90
 -> Cible définie : 90.0 deg
```

## Optimisation des performances

### Optimisation de compilation

```bash
# Version release optimisée
CXXFLAGS="-O3 -DNDEBUG" make

# Activer la LTO (Link Time Optimization)
cmake -DCMAKE_INTERPROCEDURAL_OPTIMIZATION=TRUE ..
```

### Optimisation temps réel à l'exécution

```cpp
// Ordonnanceur temps réel haute priorité
struct sched_param param;
param.sched_priority = 99;
sched_setscheduler(0, SCHED_FIFO, &param);

// Affinité CPU dédiée
cpu_set_t cpuset;
CPU_ZERO(&cpuset);
CPU_SET(2, &cpuset);  // Épingler sur le cœur CPU 2
sched_setaffinity(0, sizeof(cpu_set_t), &cpuset);
```

### Optimisation mémoire

```cpp
// Pré-allouer un pool de trames
std::vector<can_frame> frame_pool;
frame_pool.reserve(1000);

// Éviter toute allocation dynamique sur la pile temps réel
uint8_t data[8];
```

## Débogage

### Supervision du bus CAN

```bash
# Observer tout le trafic CAN
sudo candump can0

# Filtrer sur un identifiant CAN spécifique
sudo candump can0,0C0:7FF
```

### Traces de débogage

```cpp
// Logs conditionnels à la compilation
#ifdef DEBUG
    std::cout << "Debug: " << message << std::endl;
#endif

// Traces d'exécution
const bool debug = true;
if (debug) {
    printf("Pos: %.3f, Kp: %.1f, Kd: %.1f\n", pos, kp, kd);
}
```

## Tests

### Tests unitaires

```bash
# Installer Google Test
sudo apt-get install libgtest-dev

# Compiler avec les tests activés
cmake -DBUILD_TESTING=ON ..
make

# Exécuter les tests
./tests/robstride_test
```

### Tests d'intégration

```bash
# Test de connexion moteur
make test

# Test manuel en ligne de commande
sudo ./build/robstride-mit-position --test

# Compiler et lancer l'exemple de base
g++ -std=c++17 -I../include examples/basic_control.cpp -o basic_control
sudo ./basic_control 11
```

## Dépannage

### Erreurs de compilation

```bash
# Vérifier la version du compilateur (GCC 7+ requis)
g++ --version

# Vérifier CMake (3.12+ requis)
cmake --version

# Nettoyer et recompiler
make clean
make
```

### Erreurs d'exécution

```bash
# Vérifier l'état de l'interface can0
ip link show can0

# Vérifier les groupes de l'utilisateur (dialout recommandé)
groups

# Vérifier le périphérique réseau CAN dans sysfs
ls -l /sys/class/net/can0
```

## Déploiement

### Service systemd

```bash
# Installer le service systemd
sudo cp scripts/robstride.service /etc/systemd/system/
sudo systemctl enable robstride
sudo systemctl start robstride
```

### Docker

```dockerfile
FROM ubuntu:20.04
RUN apt-get update && apt-get install -y build-essential cmake
COPY . /app
WORKDIR /app
RUN make
CMD ["./build/robstride-mit-position"]
```

## Licence

Licence MIT — voir le fichier [LICENSE](../LICENSE).

## Contribution

Les signalements d'anomalies (Issues) et propositions d'amélioration (Pull Requests) sont les bienvenus.

## Support

- [Documentation principale](../README.md)
- [Signaler un problème](https://github.com/tianrking/robstride-control/issues)
