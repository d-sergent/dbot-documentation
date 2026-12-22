# -*- coding: utf-8 -*-
"""
ApplyPA12CFMaterials.py — Script d'harmonisation des densités apparentes FDM & Calcul du Poids Réel
Projet : Robot Humanoïde D-Bot V1 (Torse & Bassin)
=============================================================================
Ce script s'exécute directement dans Fusion 360 (Raccourci Shift + S > Exécuter).
Il applique les 3 catégories actives de matériaux calibrés FDM (PA12-CF) aux géométries pleines :
  1. Catégorie COSMETIC (Infill 15% gyroïde) : 0,56 g/cm3 (560 kg/m3)
     Carénages, trappes, collet cou, paniers batteries & capots, supports/liaisons hanches.
  2. Catégorie COQUE_5MM (Coque 5mm infill 15% gyroïde) : 0,70 g/cm3 (700 kg/m3)
     Coque Torse (Plastron_Ventral_Torse hors ceinture Alu), Châssis Bassin, Support Jetson.
  3. Catégorie SUPPORTS_INTERNES_30 (Infill 30% gyroïde) : 0,75 g/cm3 (750 kg/m3)
     Platines pectorales, supports sommet/abdomen/bassin/RSD30L5/mini-onduleur, pont pectoral.

Corrections critiques (22/12/2026) :
  - Lecture de la densité via l'identifiant stable indépendant de la locale Fusion
    ('structural_Density', repli sur 'Density' / 'Densité' / 'Masse volumique').
  - Unité interne API Fusion = kg/m3 (1 g/cm3 = 1000 kg/m3), jamais g/cm3 brut.
  - Résolution des doublons de nom dans design.materials : ne réutilise un matériau
    existant QUE si sa densité correspond à la cible (+/- 5 kg/m3), sinon sélectionne
    le bon doublon ou en crée une copie calibrée (évite le piège 1015 kg/m3).
  - Mise à jour synchronisée de comp.material ET body.material (en protégeant strictement
    les composants mixtes contenant du métal, ex. Plastron_Ventral_Torse + ceinture Alu 7075).
  - Garde-fou final signalant tout corps ou composant PA12-CF encore > 900 kg/m3.

Exporte automatiquement l'audit métrologique calibré en JSON.
"""

import adsk.core
import adsk.fusion
import os
import json
import re
import traceback

# Barème des densités apparentes calibrées FDM aligné sur Torse-123 v54_assainissement (en g/cm3)
# Ordre de priorité : les règles les plus spécifiques (SUPPORTS_INTERNES_30 / COQUE_5MM) avant COSMETIC.
DENSITY_SPECS = {
    "SUPPORTS_INTERNES_30": {
        "name": "PA12-CF (Infill 30% Gyroïde)",
        "target_density_g_cm3": 0.75,
        "keywords": [
            "platine_pectorale_gauche_pa12cf", "platine_pectorale_droite_pa12cf",
            "support_sommet_secu_pa12cf", "support_sommet_spresense_pa12cf",
            "support_abdomen_gauche_pa12cf", "support_abdomen_droit_pa12cf",
            "support_bassin_plateau_bas_pa12cf", "support_bassin_rack_arriere_pa12cf",
            "pont_pectoral_couche2_pa12cf", "support_rsd30l5_5v_pa12cf",
            "support_mini_onduleur_pa12cf", "supports_et_platines_internes",
        ],
    },
    "COQUE_5MM": {
        "name": "PA12-CF (Coque 5mm Infill 15% Gyroide)",
        "target_density_g_cm3": 0.70,
        "keywords": [
            "plastron_ventral_torse", "chassis_structurel_bassin",
            "support_jetson_orin_nano_pa12cf", "torse_haut_c1", "torse_haut_c2",
            "bassin_pelvis",
        ],
    },
    "COSMETIC": {
        "name": "PA12-CF (Cosmetique Infill 15% Gyroide)",
        "target_density_g_cm3": 0.56,
        "keywords": [
            "panier_batterie_droit", "panier_batterie_gauche", "panier_batterie_coulissant",
            "capot_droit", "capot_gauche", "capot_verrouillage_batterie",
            "support batterie central", "fixation batterie",
            "carenage_pectoral", "carenage_dorsal", "carenage_lombaire",
            "plastron_abdominal", "trappe_inferieure", "cou - tube collet",
            "support_hanche", "liaison_hanche",
            "capot_protection_hanche", "capot_lateral_hanche",
            "hanche_gauche", "hanche_droite",
            "platine_connectique_facade", "trappe_pectorale", "trappe_abdominale",
            "coquille_hanche",
        ],
    },
}

METAL_BODY_PATTERN = re.compile(
    r"(?:^|[^a-z0-9])(ceinture|alu|aluminium|7075|6060|vis|insert|traverse|spacer|plate|acier|steel)(?:$|[^a-z0-9])",
    re.IGNORECASE,
)
METAL_MAT_KEYWORDS = ("alu", "acier", "steel", "inox", "laiton", "brass", "cuivre", "copper", "titane", "titanium")
DENSITY_TOL_KG_M3 = 5.0
UNSCALED_PA12_THRESHOLD_KG_M3 = 900.0
JSON_EXPORT_PATH = "/Users/Shared/Mon Google Drive Physique/Documentation/01_Mecanique_et_Chassis/Torse_et_Bassin/Audits/AUDIT_METROLOGIQUE_Torse_et_Bassin_Calibre.json"


def find_density_prop(material):
    """Retourne la propriété densité (SI kg/m3) quelle que soit la locale Fusion 360."""
    if not material or not material.materialProperties:
        return None
    props = material.materialProperties
    prop = props.itemById("structural_Density")
    if prop:
        return prop
    for exact_name in ("Density", "Densité", "Masse volumique"):
        prop = props.itemByName(exact_name)
        if prop:
            return prop
    for pp in props:
        nl = pp.name.lower()
        if "density" in nl or "densit" in nl or "masse volum" in nl:
            return pp
    return None


def get_material_density_kg_m3(material):
    """Retourne la densité d'un matériau Fusion en kg/m3, ou None si indisponible."""
    prop = find_density_prop(material)
    if not prop:
        return None
    try:
        return float(prop.value)
    except Exception:
        return None


def is_metal_body(body):
    """Protège tout corps métallique par son nom (frontières de mots) ou son matériau courant."""
    if METAL_BODY_PATTERN.search(body.name):
        return True
    if body.material:
        mat_lower = body.material.name.lower()
        if any(m in mat_lower for m in METAL_MAT_KEYWORDS):
            return True
    return False


def get_or_create_material(design, base_material, spec_name, target_density_g_cm3):
    """
    Récupère un matériau existant portant LE BON NOM ET LA BONNE DENSITE (+/- 5 kg/m3),
    ou crée une copie calibrée en SI (kg/m3).
    Evite le piège des doublons de nom dans design.materials (ex. copie héritée à 1015 kg/m3).
    """
    target_kg_m3 = float(target_density_g_cm3) * 1000.0
    spec_name_norm = spec_name.strip().lower()

    # 1. Priorité aux matériaux déjà assignés à des corps avec le bon nom ET la bonne densité
    usage_counts = {}
    matching_mats = []
    for mat in design.materials:
        if mat.name.strip().lower() != spec_name_norm:
            continue
        rho = get_material_density_kg_m3(mat)
        if rho is not None and abs(rho - target_kg_m3) <= DENSITY_TOL_KG_M3:
            matching_mats.append(mat)

    if matching_mats:
        if len(matching_mats) == 1:
            return matching_mats[0]
        # En cas de doublons déjà valides, réutiliser l'instance la plus répandue dans l'assemblage
        for comp in design.allComponents:
            for body in comp.bRepBodies:
                bm = body.material
                if bm:
                    for idx, cand in enumerate(matching_mats):
                        if bm == cand:
                            usage_counts[idx] = usage_counts.get(idx, 0) + 1
        if usage_counts:
            best_idx = max(usage_counts, key=usage_counts.get)
            return matching_mats[best_idx]
        return matching_mats[0]

    # 2. Aucun doublon conforme : créer une nouvelle copie et forcer la densité exacte en kg/m3
    new_mat = None
    try:
        new_mat = design.materials.addByCopy(base_material, spec_name)
    except Exception:
        try:
            new_mat = design.materials.addByCopying(base_material, spec_name)
        except Exception:
            pass

    if not new_mat:
        return base_material

    new_density_prop = find_density_prop(new_mat)
    if new_density_prop:
        new_density_prop.value = target_kg_m3

    verified_rho = get_material_density_kg_m3(new_mat)
    if verified_rho is None or abs(verified_rho - target_kg_m3) > DENSITY_TOL_KG_M3:
        raise RuntimeError(
            f"Échec de calibration densité pour '{spec_name}' : "
            f"obtenu {verified_rho} kg/m3 au lieu de {target_kg_m3} kg/m3."
        )

    return new_mat


def find_remaining_unscaled_pa12(design):
    """Détecte tout corps ou composant nommé PA12-CF encore au-dessus de 900 kg/m3."""
    bad_bodies = []
    bad_comps = []
    for comp in design.allComponents:
        cm = comp.material
        if cm and "pa12" in cm.name.lower():
            rho = get_material_density_kg_m3(cm)
            if rho is not None and rho > UNSCALED_PA12_THRESHOLD_KG_M3:
                bad_comps.append((comp.name, cm.name, round(rho, 1)))
        for body in comp.bRepBodies:
            bm = body.material
            if bm and "pa12" in bm.name.lower():
                rho = get_material_density_kg_m3(bm)
                if rho is not None and rho > UNSCALED_PA12_THRESHOLD_KG_M3:
                    bad_bodies.append((comp.name, body.name, bm.name, round(rho, 1)))
    return bad_bodies, bad_comps


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)

        if not design:
            if ui:
                ui.messageBox("Veuillez exécuter ce script avec un assemblage 3D actif (Design).", "D-Bot Materials")
            return

        root_comp = design.rootComponent

        # -------------------------------------------------------------
        # 0. Mesure initiale globale de l'assemblage
        # -------------------------------------------------------------
        initial_assembly_mass_kg = root_comp.physicalProperties.mass
        com_init = root_comp.physicalProperties.centerOfMass
        com_init_mm = [com_init.x * 10.0, com_init.y * 10.0, com_init.z * 10.0]

        # -------------------------------------------------------------
        # 1. Recherche du matériau PA12-CF et apparence de référence
        # -------------------------------------------------------------
        ref_material = None
        ref_appearance = None

        for comp in design.allComponents:
            c_name = comp.name.lower()
            if any(k in c_name for k in ("carenage", "cou", "lombaire", "panier", "torse")):
                for b in comp.bRepBodies:
                    if b.material and ("pa12" in b.material.name.lower() or "nylon" in b.material.name.lower()):
                        ref_material = b.material
                        if b.appearance:
                            ref_appearance = b.appearance
                        break
            if ref_material:
                break

        if not ref_material:
            for mat in design.materials:
                if any(k in mat.name.lower() for k in ("pa12", "nylon", "carbon")):
                    ref_material = mat
                    break

        if not ref_appearance:
            for app_item in design.appearances:
                if any(k in app_item.name.lower() for k in ("pa12", "carbon", "black", "noir")):
                    ref_appearance = app_item
                    break

        if not ref_material and len(design.materials) > 0:
            ref_material = design.materials.item(0)

        if not ref_material:
            if ui:
                ui.messageBox(
                    "Aucun matériau physique n'a pu servir de base.\n"
                    "Veuillez affecter au moins un matériau physique à une pièce.",
                    "Erreur Initialisation",
                )
            return

        # -------------------------------------------------------------
        # 2. Récupération / Création des matériaux calibrés FDM (vérifiés en kg/m3)
        # -------------------------------------------------------------
        cat_materials = {}
        for cat_key, spec in DENSITY_SPECS.items():
            cat_materials[cat_key] = get_or_create_material(
                design, ref_material, spec["name"], spec["target_density_g_cm3"]
            )

        # -------------------------------------------------------------
        # 3. Application ciblée (composant + corps) en protégeant les métaux
        # -------------------------------------------------------------
        modified_components = []
        total_delta_g = 0.0

        for comp in design.allComponents:
            c_name_lower = comp.name.lower()
            target_cat = None

            for cat_key, spec in DENSITY_SPECS.items():
                if any(k in c_name_lower for k in spec["keywords"]):
                    target_cat = cat_key
                    break

            if not target_cat:
                continue

            target_mat = cat_materials[target_cat]
            target_kg_m3 = DENSITY_SPECS[target_cat]["target_density_g_cm3"] * 1000.0
            mass_before_comp = comp.physicalProperties.mass * 1000.0
            body_count = 0

            # Ne pas écraser comp.material sur un composant mixte contenant un corps métallique
            # (ex. Plastron_Ventral_Torse qui inclut la ceinture Aluminium 7075).
            has_metal_body = any(is_metal_body(b) for b in comp.bRepBodies)
            comp_mat_updated = False
            if not has_metal_body:
                cur_comp_rho = get_material_density_kg_m3(comp.material)
                if comp.material != target_mat or cur_comp_rho is None or abs(cur_comp_rho - target_kg_m3) > DENSITY_TOL_KG_M3:
                    comp.material = target_mat
                    comp_mat_updated = True

            for body in comp.bRepBodies:
                if is_metal_body(body):
                    continue
                saved_app = body.appearance
                try:
                    body.material = target_mat
                    if saved_app:
                        body.appearance = saved_app
                    elif ref_appearance:
                        body.appearance = ref_appearance
                    body_count += 1
                except Exception:
                    pass

            mass_after_comp = comp.physicalProperties.mass * 1000.0
            delta_comp = mass_after_comp - mass_before_comp
            total_delta_g += delta_comp

            modified_components.append({
                "name": comp.name,
                "category": target_cat,
                "mat_name": target_mat.name,
                "density_g_cm3": DENSITY_SPECS[target_cat]["target_density_g_cm3"],
                "density_kg_m3_verified": round(get_material_density_kg_m3(target_mat) or 0.0, 1),
                "comp_material_updated": comp_mat_updated,
                "bodies_updated": body_count,
                "mass_before_g": round(mass_before_comp, 2),
                "mass_after_g": round(mass_after_comp, 2),
                "delta_g": round(delta_comp, 2),
            })

        # -------------------------------------------------------------
        # 4. Vérification finale des doublons non calibrés (> 900 kg/m3)
        # -------------------------------------------------------------
        bad_bodies, bad_comps = find_remaining_unscaled_pa12(design)

        # -------------------------------------------------------------
        # 5. Calculs des masses réalistes par sous-ensemble
        # -------------------------------------------------------------
        final_assembly_mass_kg = root_comp.physicalProperties.mass
        com_final = root_comp.physicalProperties.centerOfMass
        com_final_mm = [
            round(com_final.x * 10.0, 2),
            round(com_final.y * 10.0, 2),
            round(com_final.z * 10.0, 2),
        ]

        torse_mass_g = 0.0
        bassin_mass_g = 0.0
        battery_mass_g = 0.0

        for occ in root_comp.allOccurrences:
            try:
                comp = occ.component
                c_name_l = comp.name.lower()
                occ_mass = occ.physicalProperties.mass * 1000.0
                occ_com_z = occ.physicalProperties.centerOfMass.z * 10.0

                if any(k in c_name_l for k in ("panier_batterie", "capot_droit", "capot_gauche", "batterie", "battery")):
                    battery_mass_g += occ_mass

                if occ_com_z >= 1030.0 or any(k in c_name_l for k in ("torse", "carenage", "plastron", "cou", "colonne", "epaule")):
                    torse_mass_g += occ_mass
                else:
                    bassin_mass_g += occ_mass
            except Exception:
                pass

        torse_sans_batterie_kg = max(0.0, (torse_mass_g - battery_mass_g) / 1000.0)

        # -------------------------------------------------------------
        # 6. Export JSON de l'Audit Métrologique Calibré
        # -------------------------------------------------------------
        audit_data = {
            "metadata": {
                "document_name": design.rootComponent.name,
                "type": "AUDIT_METROLOGIQUE_CALIBRE_FDM",
                "methodology": "Densites Apparentes FDM Equivalentes (OrcaSlicer / Qidi Plus 4)",
            },
            "realistic_mass_summary": {
                "assembly_total_mass_kg": round(final_assembly_mass_kg, 2),
                "assembly_initial_mass_kg": round(initial_assembly_mass_kg, 2),
                "assembly_gain_net_kg": round(initial_assembly_mass_kg - final_assembly_mass_kg, 2),
                "torse_haut_avec_batterie_kg": round(torse_mass_g / 1000.0, 2),
                "torse_haut_hors_batterie_kg": round(torse_sans_batterie_kg, 2),
                "bassin_pelvis_total_kg": round(bassin_mass_g / 1000.0, 2),
                "paniers_et_capots_batterie_kg": round(battery_mass_g / 1000.0, 2),
            },
            "center_of_mass_mm": {
                "before": [round(x, 2) for x in com_init_mm],
                "after": com_final_mm,
                "delta_z_mm": round(com_final_mm[2] - com_init_mm[2], 2),
            },
            "unscaled_pa12_warnings": {
                "bodies": bad_bodies,
                "components": bad_comps,
            },
            "calibrated_components": modified_components,
        }

        try:
            os.makedirs(os.path.dirname(JSON_EXPORT_PATH), exist_ok=True)
            with open(JSON_EXPORT_PATH, "w", encoding="utf-8") as f:
                json.dump(audit_data, f, indent=2, ensure_ascii=False)
            json_status = f"OK : Fichier exporté : {os.path.basename(JSON_EXPORT_PATH)}"
        except Exception as e:
            json_status = f"WARN : Erreur export JSON : {str(e)}"

        # -------------------------------------------------------------
        # 7. Message Box de Synthèse d'Ingénierie
        # -------------------------------------------------------------
        gain_kg = initial_assembly_mass_kg - final_assembly_mass_kg
        warn_line = (
            "OK : Aucun corps/composant PA12-CF > 900 kg/m3."
            if not bad_bodies and not bad_comps
            else f"ATTENTION : {len(bad_bodies)} corps et {len(bad_comps)} composants PA12-CF encore > 900 kg/m3 !"
        )
        report_msg = (
            "=== BILAN PRECIS DU POIDS REEL DU TORSE & BASSIN (D-BOT) ===\n\n"
            f"1. MASSE TOTALE ASSEMBLAGE : {final_assembly_mass_kg:.2f} kg  (au lieu de {initial_assembly_mass_kg:.2f} kg)\n"
            f"   -> Delta net : {-gain_kg:+.2f} kg ({-gain_kg * 1000:+.0f} g)\n\n"
            "2. DECOMPOSITION PAR SOUS-ENSEMBLE :\n"
            f"   - HAUT DU TORSE (hors paniers/capots) : {torse_sans_batterie_kg:.2f} kg\n"
            f"   - PANIERS + CAPOTS BATTERIE : {battery_mass_g / 1000.0:.2f} kg\n"
            f"   - TOTAL HAUT DU TORSE EQUIPE : {torse_mass_g / 1000.0:.2f} kg\n"
            f"   - BASSIN / BERCEAU PELVIEN : {bassin_mass_g / 1000.0:.2f} kg\n\n"
            "3. CENTRE DE MASSE (CoM) :\n"
            f"   - X = {com_final_mm[0]:.2f} mm, Y = {com_final_mm[1]:.2f} mm, Z = {com_final_mm[2]:.2f} mm\n"
            f"   - Delta Z : {com_final_mm[2] - com_init_mm[2]:+.2f} mm\n\n"
            f"4. CONTROLE DOUBLONS PA12-CF : {warn_line}\n"
            f"{json_status}"
        )

        if ui:
            ui.messageBox(report_msg, "D-Bot V1 — Poids Réel du Torse")

    except Exception:
        if ui:
            ui.messageBox(f"Échec de l'exécution :\n{traceback.format_exc()}", "Erreur Python")
