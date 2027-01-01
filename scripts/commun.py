"""Fonctions partagées : configuration, démarrage de QGIS, accès aux couches."""
import atexit
import shutil
import sys
import tempfile
from pathlib import Path

import yaml
from qgis.core import QgsApplication, QgsSettings, QgsVectorLayer

RACINE = Path(__file__).resolve().parent.parent


def charger_config():
    with open(RACINE / "scripts" / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def chemin(cfg, cle):
    """Chemin absolu d'une entrée de la section « chemins »."""
    return RACINE / cfg["chemins"][cle]


def demarrer_qgis():
    """Lance QGIS sans interface, dans un profil temporaire.

    Le profil isolé évite de dépendre des réglages de l'utilisateur, et de les modifier.
    """
    profil = tempfile.mkdtemp(prefix="qgis_swellendam_")
    atexit.register(shutil.rmtree, profil, ignore_errors=True)
    app = QgsApplication([], False, profil)
    app.initQgis()
    reglages = QgsSettings()
    # Pas de fichiers -wal / -shm à côté des GeoPackage.
    reglages.setValue("qgis/walForSqlite3", False)
    # Pas de nom d'utilisateur dans le projet enregistré.
    reglages.setValue("projects/anonymize_saved_projects", True, QgsSettings.Core)
    return app


def ouvrir(fichier, table, filtre=""):
    """Ouvre une couche vectorielle, avec un filtre éventuel, ou arrête le script."""
    couche = QgsVectorLayer(f"{Path(fichier).as_posix()}|layername={table}", table, "ogr")
    if not couche.isValid():
        sys.exit(f"ARRÊT : couche introuvable ou invalide : {table} ({fichier})")
    if filtre and not couche.setSubsetString(filtre):
        sys.exit(f"ARRÊT : filtre refusé sur {table} : {filtre}")
    return couche
