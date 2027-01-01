"""Étape 3/3 : contrôle le projet QGIS et corrige ses filtres si besoin.

À relancer seul après une modification manuelle du projet : rétablit les
filtres de config.yaml et refuse un projet dont une couche est cassée
ou pointe hors du dépôt.
"""
import sys
from pathlib import Path

from commun import RACINE, charger_config, chemin, demarrer_qgis
from qgis.core import QgsProject, QgsVectorLayer

cfg = charger_config()
app = demarrer_qgis()
fichier = str(chemin(cfg, "projet"))
projet = QgsProject.instance()
if not projet.read(fichier):
    sys.exit(f"ARRÊT : lecture du projet : {projet.error()}")

FILTRES = {
    "roads_34S": cfg["traitement"]["filtre_routes"],
    "houses_restaurants_500m": f'"AREA" > {cfg["seuils"]["surface_min_m2"]}',
}
vues, corrections = {}, 0
for couche in projet.mapLayers().values():
    if not isinstance(couche, QgsVectorLayer):
        continue
    source = couche.source().split("|")
    table = next((p[len("layername="):] for p in source if p.startswith("layername=")), None)
    if not couche.isValid():
        sys.exit(f"ARRÊT : couche cassée : {couche.name()}")
    if not Path(source[0]).resolve().is_relative_to(RACINE):
        sys.exit(f"ARRÊT : {couche.name()} pointe hors du dépôt : {source[0]}")
    filtre = FILTRES.get(table, "")
    if couche.subsetString() != filtre:
        # Remplacer l'ancien filtre, et non le compléter : voir le rapport, section 6.
        if not couche.setSubsetString(filtre):
            sys.exit(f"ARRÊT : filtre refusé sur {table} : {filtre}")
        corrections += 1
        print(f"  filtre corrigé : {table}")
    vues[table] = couche.featureCount()

manquantes = {"solution", *FILTRES} - vues.keys()
if manquantes:
    sys.exit(f"ARRÊT : couches absentes du projet : {', '.join(sorted(manquantes))}")
if vues["houses_restaurants_500m"] != vues["solution"]:
    sys.exit("ARRÊT : le filtre de surface et la couche solution ne concordent pas : "
             f"{vues['houses_restaurants_500m']} contre {vues['solution']}")
if corrections and not projet.write(fichier):
    sys.exit(f"ARRÊT : écriture du projet : {projet.error()}")
print(f"  {len(vues)} couches valides, {corrections} correction(s), "
      f"solution : {vues['solution']} bâtiments")
