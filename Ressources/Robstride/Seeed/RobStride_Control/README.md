# RobStride Control

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![C++](https://img.shields.io/badge/C++-17-blue.svg)](https://en.wikipedia.org/wiki/C%2B%2B17)
[![Python](https://img.shields.io/badge/Python-3.8%2B-green.svg)](https://www.python.org/downloads/)
[![Rust](https://img.shields.io/badge/Rust-1.70%2B-orange.svg)](https://www.rust-lang.org/)

Bibliothèque haute performance de contrôle moteur pour actionneurs RobStride, avec implémentations en Python, C++ et Rust.

> **Note D-Bot** : Les doublons multilingues (`README_zh.md`, `README_es.md`) ainsi que le dossier d'exemples Arduino (`arduino/`) ont été archivés dans `../Archives/RobStride_Control/` afin de conserver uniquement la documentation active francophone et pertinente pour le projet.

## Démarrage rapide

```bash
# Configuration de l'environnement CAN Linux (SocketCAN)
sudo apt-get install can-utils
sudo ip link set can0 type can bitrate 1000000
sudo ip link set up can0

# Python
cd python && pip install -r requirements.txt
python3 src/position_control.py 11

# C++
cd cpp && make && sudo ./build/robstride-mit-position 11

# Rust
cd rust && cargo run --release -- 11
```

## Langages supportés

| Langage | Fréquence de contrôle | Latence | Empreinte mémoire | Plateforme |
|---------|-----------------------|---------|-------------------|------------|
| Python  | 100 Hz                | 5 ms    | 50 Mo             | Linux      |
| C++     | 200 Hz                | 1 ms    | 10 Mo             | Linux      |
| Rust    | 150 Hz                | 2 ms    | 15 Mo             | Linux      |

## Structure du projet

```text
├── python/          # Implémentation Python
├── cpp/             # Implémentation C++
├── rust/            # Implémentation Rust
└── scripts/         # Scripts de compilation et de configuration CAN
```

## Actionneurs supportés

- **RS-00** : 17 Nm, 50 rad/s
- **RS-01** : 17 Nm, 44 rad/s
- **RS-02** : 17 Nm, 44 rad/s
- **RS-03** : 60 Nm, 50 rad/s
- **RS-04** : 120 Nm, 15 rad/s
- **RS-05** : 17 Nm, 33 rad/s
- **RS-06** : 60 Nm, 20 rad/s

## Documentation

- [Python](python/README.md)
- [C++](cpp/README.md)
- [Rust](rust/README.md)

## Exemples

### Python

```python
from src.position_control import PositionControllerMIT
controller = PositionControllerMIT(11)
controller.connect()
controller.set_angle(90.0)
```

### C++

```cpp
CanInterface can;
can.init("can0");
enable_motor(can.socket(), 11);
write_operation_frame(can.socket(), 11, M_PI / 2, 30.0, 0.5);
```

### Rust

```rust
let socket = Arc::new(Mutex::new(CanSocket::open("can0")?));
enable_motor(&socket, 11)?;
write_operation_frame(&socket.lock()?, 11, std::f64::consts::PI / 2.0, 30.0, 0.5)?;
```

## Licence

Licence MIT — voir le fichier [LICENSE](LICENSE).

## Support

- Issues GitHub : https://github.com/tianrking/robstride-control/issues
