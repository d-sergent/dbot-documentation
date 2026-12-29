"""
dbot/config.py — Configuration centralisée du robot D-Bot
=========================================================
Source de vérité unique pour toutes les constantes matérielles.
Toujours importer depuis ici, jamais définir de constantes en dur
dans les modules individuels.
"""

import math

def _detect_can_channel() -> str:
    """Détecte dynamiquement l'interface réseau CAN gérée par le driver gs_usb (InnoMaker)."""
    import os
    try:
        for iface in os.listdir('/sys/class/net'):
            if iface.startswith('can'):
                driver_path = f'/sys/class/net/{iface}/device/driver'
                if os.path.exists(driver_path):
                    driver_link = os.readlink(driver_path)
                    if 'gs_usb' in driver_link:
                        return iface
    except Exception:
        pass
    return 'can1'  # Fallback de secours

# ── Bus CAN ────────────────────────────────────────────────
CAN_CHANNEL = _detect_can_channel()
CAN_BITRATE = 1_000_000   # 1 Mbps (standard RobStride)

# ── IDs Moteurs ────────────────────────────────────────────
# Cou
NECK_PAN_ID  = 1   # Pan  : rotation gauche/droite
NECK_TILT_ID = 2   # Tilt : inclinaison avant/arrière

# ── Limites Mécaniques Cou (Doc 32 §3 — V2 Option A) ──────
# Note : Le firmware RobStride ne supporte pas de bornes d'angles matérielles en EEPROM.
# Ces limites logicielles sont impérativement appliquées dans Python (clamp_pan / clamp_tilt).
PAN_MIN_RAD  = math.radians(-65)   # -1.134 rad
PAN_MAX_RAD  = math.radians( 65)   # +1.134 rad
TILT_MIN_RAD = math.radians(-25)   # -0.436 rad (haut)
TILT_MAX_RAD = math.radians( 29)   # +0.506 rad (bas)

# ── Configuration Asservissement Cou (Rigidité sous charge) ─
NECK_SPEED_LIMIT = math.radians(30.0)  # 30°/s max (vitesse nominale optimisée pour l'asservissement)

# Moteur Pan (Axe horizontal : inertie de rotation)
PAN_LOC_KP = 50.0    # Rigidité position
PAN_SPD_KP =  5.0    # Amortissement vitesse (augmenté pour plus de douceur)
PAN_SPD_KI =  0.05   # Compensation intégrale

# Moteur Tilt (Axe vertical : lutte contre la gravité de la tête lourde)
# Un amortissement (spd_kp) plus élevé est nécessaire pour empêcher la tête de vibrer/rebondir de haut en bas.
TILT_LOC_KP = 50.0   # Rigidité maintenue haute
TILT_SPD_KP =  9.0   # Amortissement fortement augmenté pour contrer l'élasticité
TILT_SPD_KI =  0.05

# ── Alimentation (référence Wanptek) ──────────────────────
POWER_VOLTAGE    = 48.0   # Volts (Tension nominale des RS-05)
POWER_CURRENT_NECK = 5.0  # Ampères — limite pour 2× RS-05

# ── Vision (OAK-D Pro) ─────────────────────────────────────
OAK_DEVICE_ID  = None   # None = premier détecté automatiquement
OAK_RESOLUTION = (1920, 1080)
OAK_FPS        = 30

# ── Audio (ReSpeaker) ──────────────────────────────────────
RESPEAKER_RATE    = 16000   # Hz
RESPEAKER_CHANNELS = 6      # 6 mics physiques (4 utilisés pour DOA)

# ── IMU (BMI270 - torse) ───────────────────────────────────
IMU_I2C_BUS     = 1
IMU_I2C_ADDRESS = 0x68
IMU_SAMPLE_RATE = 100   # Hz
