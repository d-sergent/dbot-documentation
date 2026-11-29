# RobStride Control Rust

Implémentation Rust de la bibliothèque de contrôle moteur RobStride, garantissant la sûreté mémoire et la sécurité de concurrence pour les boucles CAN temps réel.

## Fonctionnalités

- **Sûreté mémoire** : garanties du système de types Rust sans ramasse-miettes
- **Haute performance** : fréquence de contrôle de 150 Hz avec une latence d'environ 2 ms
- **Concurrence sûre** : synchronisation thread-safe via `Arc` + `Mutex` et atomiques
- **Typage fort** : détection des erreurs à la compilation
- **Intégration Cargo** : gestion standard des dépendances et builds reproductibles

## Prérequis système

- Rust 1.70+
- Système Linux avec support SocketCAN
- Interface matérielle CAN

## Installation

### Installer Rust

```bash
# Installer la chaîne d'outils Rust via rustup
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# Recharger l'environnement shell
source ~/.cargo/env
```

### Compiler le projet

```bash
# Cloner le dépôt
git clone https://github.com/tianrking/robstride-control.git
cd robstride-control/rust

# Compiler en mode release
cargo build --release

# Exécuter sur l'ID moteur 11
cargo run --release -- 11
```

## Démarrage rapide

### Utilisation minimale

```rust
use socketcan::{CanSocket, CanFrame, EmbeddedFrame};
use std::sync::{Arc, Mutex};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let motor_id: u8 = 11;

    // Ouvrir le socket CAN
    let socket = Arc::new(Mutex::new(
        CanSocket::open("can0")?
    ));

    // Activer le moteur
    enable_motor(&socket, motor_id)?;

    // Sélectionner le mode MIT (0)
    set_mode_raw(&socket, motor_id, 0)?;

    // Envoyer une commande de position (90 deg = pi/2 rad)
    write_operation_frame(
        &socket.lock()?,
        motor_id,
        std::f64::consts::PI / 2.0,
        30.0, // Kp
        0.5   // Kd
    )?;

    Ok(())
}
```

### Compilation et exécution

```bash
# Mode développement (compilation rapide)
cargo run -- 11

# Mode release (optimisé)
cargo run --release -- 11

# Lancer directement le binaire compilé
./target/release/robstride-mit-position 11
```

## Référence API

### Interface CAN

```rust
// Ouvrir un socket CAN
let socket = CanSocket::open("can0")?;

// Envoyer une trame étendue
let can_id = CanId::extended(0x12345678)?;
let frame = CanFrame::new(can_id, &[0x01, 0x02, 0x03, 0x04])?;
socket.write_frame(&frame)?;

// Lire une trame avec timeout
socket.set_read_timeout(Duration::from_millis(100))?;
let frame = socket.read_frame()?;
```

### Fonctions de commande moteur

```rust
// Activation du moteur
fn enable_motor(socket_arc: &Arc<Mutex<CanSocket>>, motor_id: u8) -> Result<()>

// Sélection du mode de contrôle
fn set_mode_raw(socket_arc: &Arc<Mutex<CanSocket>>, motor_id: u8, mode: i8) -> Result<()>

// Écriture de paramètre/limite
fn write_limit(socket_arc: &Arc<Mutex<CanSocket>>, motor_id: u8,
               param_id: u16, limit: f32) -> Result<()>

// Envoi d'une trame d'opération MIT
fn write_operation_frame(socket: &CanSocket, motor_id: u8,
                        pos: f64, kp_val: f64, kd_val: f64) -> Result<()>
```

### Constantes du protocole

```rust
// Types de communication
const COMM_ENABLE: u32 = 3;
const COMM_OPERATION_CONTROL: u32 = 1;
const COMM_WRITE_PARAMETER: u32 = 18;

// Modes de contrôle
const MODE_MIT: i8 = 0;
const MODE_POSITION: i8 = 1;
const MODE_SPEED: i8 = 2;

// Identifiants de paramètres
const PARAM_MODE: u16 = 0x7005;
const PARAM_VELOCITY_LIMIT: u16 = 0x7017;
const PARAM_TORQUE_LIMIT: u16 = 0x700B;
```

## Boucle de contrôle

### Boucle temps réel en mode MIT

```rust
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::Arc;
use std::thread;
use std::time::Duration;

// État partagé thread-safe
let running = Arc::new(AtomicBool::new(true));
let target_pos = Arc::new(AtomicU64::new(0));
let kp = Arc::new(AtomicU64::new(0));
let kd = Arc::new(AtomicU64::new(0));

// Thread de boucle de commande
let loop_running = running.clone();
let loop_socket = socket.clone();
let loop_pos = target_pos.clone();
let loop_kp = kp.clone();
let loop_kd = kd.clone();

thread::spawn(move || {
    control_loop(
        loop_running,
        loop_socket,
        motor_id,
        loop_pos,
        loop_kp,
        loop_kd
    );
});

fn control_loop(
    running: Arc<AtomicBool>,
    socket_arc: Arc<Mutex<CanSocket>>,
    motor_id: u8,
    pos_arc: Arc<AtomicU64>,
    kp_arc: Arc<AtomicU64>,
    kd_arc: Arc<AtomicU64>
) {
    while running.load(Ordering::SeqCst) {
        // Lire les consignes atomiques courantes
        let pos = f64::from_bits(pos_arc.load(Ordering::SeqCst));
        let kp = f64::from_bits(kp_arc.load(Ordering::SeqCst));
        let kd = f64::from_bits(kd_arc.load(Ordering::SeqCst));

        // Envoyer la trame de commande
        let socket = socket_arc.lock().unwrap();
        if let Err(e) = write_operation_frame(&socket, motor_id, pos, kp, kd) {
            eprintln!("Erreur d'envoi CAN : {}", e);
        }

        // Vider et traiter les trames d'état reçues
        while read_operation_frame(&socket) {}

        // Cadence de contrôle : 50 Hz
        thread::sleep(Duration::from_millis(20));
    }
}
```

### Contrôle interactif

```rust
use std::io::{self, Write};

fn interactive_control(
    running: Arc<AtomicBool>,
    target_pos: Arc<AtomicU64>,
    kp: Arc<AtomicU64>,
    kd: Arc<AtomicU64>
) {
    while running.load(Ordering::SeqCst) {
        let pos_deg = f64::from_bits(target_pos.load(Ordering::SeqCst)).to_degrees();
        print!("[{:.1} deg] >> ", pos_deg);
        io::stdout().flush().unwrap();

        let mut input = String::new();
        if io::stdin().read_line(&mut input).is_err() {
            break;
        }

        match input.trim() {
            "q" | "quit" | "exit" => running.store(false, Ordering::SeqCst),
            "0" | "home" => {
                target_pos.store(0.0f64.to_bits(), Ordering::SeqCst);
                println!(" -> Cible définie : 0.0 deg");
            }
            cmd if cmd.starts_with("kp ") => {
                if let Ok(val) = cmd[3..].trim().parse::<f64>() {
                    kp.store(val.to_bits(), Ordering::SeqCst);
                    println!(" -> Kp défini : {}", val);
                }
            }
            cmd if cmd.starts_with("kd ") => {
                if let Ok(val) = cmd[3..].trim().parse::<f64>() {
                    kd.store(val.to_bits(), Ordering::SeqCst);
                    println!(" -> Kd défini : {}", val);
                }
            }
            cmd => {
                if let Ok(angle_deg) = cmd.parse::<f64>() {
                    let angle_clamped = angle_deg.max(-720.0).min(720.0);
                    target_pos.store(angle_clamped.to_radians().to_bits(), Ordering::SeqCst);
                    println!(" -> Cible définie : {} deg", angle_clamped);
                }
            }
        }
    }
}
```

## Gestion des erreurs

### Types d'erreurs personnalisés

```rust
use thiserror::Error;

#[derive(Error, Debug)]
pub enum RobStrideError {
    #[error("Erreur interface CAN : {0}")]
    CanError(#[from] socketcan::Error),

    #[error("ID moteur invalide : {0}")]
    InvalidMotorId(u8),

    #[error("Paramètre hors plage : {0}")]
    ParameterOutOfRange(String),

    #[error("Moteur non connecté")]
    MotorNotConnected,
}

type Result<T> = std::result::Result<T, RobStrideError>;
```

### Validation sûre de la consigne

```rust
// Mise à jour thread-safe et bornée de la position
fn safe_update_position(
    pos_arc: &Arc<AtomicU64>,
    new_pos: f64
) -> Result<()> {
    if !new_pos.is_finite() {
        return Err(RobStrideError::ParameterOutOfRange(
            "La position doit être un nombre fini".to_string()
        ));
    }

    let clamped = new_pos.max(-2.0 * PI).min(2.0 * PI);
    pos_arc.store(clamped.to_bits(), Ordering::SeqCst);
    Ok(())
}
```

## Optimisation des performances

### Profil de compilation Cargo

```toml
# Cargo.toml
[profile.release]
lto = true              # Link Time Optimization
codegen-units = 1       # Unité de génération de code unique
panic = "abort"         # Abort immédiat pour réduire la taille binaire
opt-level = 3           # Niveau d'optimisation maximal
```

### Optimisations d'exécution

```rust
// Pré-allouer les tampons
let mut frame_buffer = Vec::with_capacity(1000);

// Éviter les allocations dynamiques sur la pile
let mut data = [0u8; 8];

// Écriture non alignée si nécessaire dans un cadre maîtrisé
unsafe {
    std::ptr::write_unaligned(data.as_mut_ptr() as *mut f32, value);
}
```

## Tests

### Tests unitaires

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_can_frame_packing() {
        let pos = 1.0;
        let kp = 30.0;
        let kd = 0.5;

        // Vérifier l'encodage de la trame
        let frame = pack_operation_frame(1, pos, kp, kd);
        assert!(frame.is_ok());
    }

    #[test]
    fn test_parameter_validation() {
        assert!(validate_kp(30.0).is_ok());
        assert!(validate_kp(-1.0).is_err());
        assert!(validate_kd(0.5).is_ok());
    }
}
```

### Tests d'intégration

```bash
# Lancer tous les tests
cargo test

# Exécuter un test ciblé
cargo test test_can_frame

# Lancer la suite d'intégration
cargo test --test integration_tests

# Lancer le programme d'exemple
cargo run --bin basic_control -- 11
```

## Débogage

### Journalisation

```rust
use log::{info, warn, error, debug};

// Cargo.toml
// [dependencies]
// log = "0.4"
// env_logger = "0.10"

fn main() {
    env_logger::init();

    info!("Démarrage du programme");
    debug!("Connexion à l'interface CAN");
    warn!("Réponse moteur lente");
    error!("Échec de communication CAN");
}
```

### Profilage de performance

```bash
# Installer cargo-flamegraph
cargo install cargo-flamegraph

# Générer un flamegraph
cargo flamegraph --bin robstride-mit-position -- 11

# Profilage CPU avec perf
perf record --call-graph=dwarf ./target/release/robstride-mit-position 11
perf report
```

## Déploiement

### Compilation statique (musl)

```bash
# Binaire statique musl
cargo build --release --target x86_64-unknown-linux-musl

# Réduire la taille du binaire
strip target/x86_64-unknown-linux-musl/release/robstride-mit-position
```

### Déploiement Docker

```dockerfile
FROM rust:1.70 as builder
WORKDIR /app
COPY . .
RUN cargo build --release

FROM debian:bullseye-slim
RUN apt-get update && apt-get install -y ca-certificates
COPY --from=builder /app/target/release/robstride-mit-position /usr/local/bin/
CMD ["robstride-mit-position"]
```

## Dépannage

### Erreurs de compilation

```bash
# Mettre à jour la chaîne Rust
rustup update

# Nettoyer le cache de build
cargo clean

# Inspecter l'arbre des dépendances
cargo tree
```

### Erreurs d'exécution

```bash
# Activer les journaux détaillés
RUST_LOG=debug cargo run -- 11

# Vérifier les droits d'accès SocketCAN / périphérique
sudo chmod 666 /dev/can0

# Inspecter l'état détaillé de l'interface CAN
ip -details link show can0
```

## Licence

Licence MIT — voir le fichier [LICENSE](../LICENSE).

## Contribution

Les signalements d'anomalies (Issues) et propositions d'amélioration (Pull Requests) sont les bienvenus.

## Support

- [Documentation principale](../README.md)
- [Signaler un problème](https://github.com/tianrking/robstride-control/issues)
