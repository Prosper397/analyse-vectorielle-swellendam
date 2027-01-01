"""Étape 1/3 : calcule toutes les couches de l'analyse à partir des données brutes.

Lit data/ et écrit output/vector_analysis.gpkg. Le fichier n'est remplacé
que si tous les calculs et tous les contrôles ont réussi.
"""
import os
import statistics
import sys

from commun import charger_config, chemin, demarrer_qgis, ouvrir
from osgeo import ogr
from qgis.core import (
    QgsApplication,
    QgsCoordinateReferenceSystem,
    QgsFeatureRequest,
    QgsGeometry,
    QgsProject,
    QgsUnitTypes,
    QgsVectorFileWriter,
)

cfg = charger_config()
app = demarrer_qgis()

# Processing est une extension : son dossier doit être ajouté au chemin Python.
sys.path.append(os.path.join(QgsApplication.pkgDataPath(), "python", "plugins"))
import processing  # noqa: E402
from processing.core.Processing import Processing  # noqa: E402

Processing.initialize()

S, T = cfg["seuils"], cfg["traitement"]
SCR = QgsCoordinateReferenceSystem.fromEpsgId(T["epsg"])
projet = QgsProject.instance()
projet.setCrs(SCR)
projet.setEllipsoid(T["ellipsoide"])
projet.setAreaUnits(QgsUnitTypes.AreaSquareMeters)
projet.setDistanceUnits(QgsUnitTypes.DistanceMeters)


def lancer(algo, **parametres):
    parametres["OUTPUT"] = "memory:"
    return processing.run(algo, parametres)["OUTPUT"]


def reprojeter(fichier, table):
    return lancer("native:reprojectlayer", INPUT=ouvrir(fichier, table), TARGET_CRS=SCR)


def tampon(couche, distance):
    return lancer("native:buffer", INPUT=couche, DISTANCE=distance,
                  SEGMENTS=T["segments_tampon"], END_CAP_STYLE=0, JOIN_STYLE=0,
                  MITER_LIMIT=2, DISSOLVE=True)


def controler(nom, couche):
    n = couche.featureCount()
    print(f"  {nom} : {n}")
    attendu = cfg["controles"]["attendus"].get(nom)
    if cfg["controles"]["actif"] and attendu is not None and n != attendu:
        sys.exit(f"ARRÊT : {nom} = {n}, attendu {attendu}. Si vous avez changé un "
                 "paramètre, passez controles.actif à false dans config.yaml.")


def union(couche):
    return QgsGeometry.unaryUnion([e.geometry() for e in couche.getFeatures()])


print("1. Reprojection")
donnees = chemin(cfg, "donnees")
couches = {f"{t}_34S": reprojeter(donnees, t)
           for t in ("roads", "schools", "restaurants", "buildings")}
couches["landuse_34S"] = reprojeter(chemin(cfg, "landuse"), "landuse")
for nom, couche in couches.items():
    print(f"  {nom} : {couche.featureCount()}")

print("2. Filtre des routes")
routes = lancer("native:extractbyexpression", INPUT=couches["roads_34S"],
                EXPRESSION=T["filtre_routes"])
controler("routes_filtrees", routes)

# Les noms de couches suivent le cours : ils ne changent pas avec les seuils.
print("3. Tampons dissous")
tampon_routes = tampon(routes, S["distance_route_m"])
tampon_ecoles = tampon(couches["schools_34S"], S["distance_ecole_m"])
tampon_restos = tampon(couches["restaurants_34S"], S["distance_restaurant_m"])

print("4. Intersection routes x écoles")
zone = lancer("native:intersection", INPUT=tampon_routes, OVERLAY=tampon_ecoles)

print("5. Extraction par localisation")   # prédicat 0 = intersecte
bien_situes = lancer("native:extractbylocation", INPUT=couches["buildings_34S"],
                     PREDICATE=[0], INTERSECT=zone)
controler("well_located_houses", bien_situes)
proches_restos = lancer("native:extractbylocation", INPUT=bien_situes,
                        PREDICATE=[0], INTERSECT=tampon_restos)
controler("houses_restaurants_500m", proches_restos)

print("6. Surface et solution")
proches_restos = lancer("native:fieldcalculator", INPUT=proches_restos,
                        FIELD_NAME="AREA", FIELD_TYPE=0, FIELD_LENGTH=10,
                        FIELD_PRECISION=2, FORMULA="$area")
solution = lancer("native:extractbyexpression", INPUT=proches_restos,
                  EXPRESSION=f'"AREA" > {S["surface_min_m2"]}')
controler("solution", solution)

print("7. Statistiques et vérifications")
entites = list(solution.getFeatures())
if entites:
    aires = [e["AREA"] for e in entites]
    print(f"  surface min {min(aires):.2f} / médiane {statistics.median(aires):.2f} / "
          f"moyenne {statistics.mean(aires):.2f} / max {max(aires):.2f} m2")
    residentiel = QgsGeometry.unaryUnion([
        e.geometry() for e in couches["landuse_34S"].getFeatures(
            QgsFeatureRequest().setFilterExpression(T["filtre_residentiel"]))])
    dedans = sum(e.geometry().within(residentiel) for e in entites)
    print(f"  entièrement en zone résidentielle : {dedans} sur {len(entites)}")
    emprises = [union(couches["schools_34S"]), union(couches["restaurants_34S"])]
    suspects = sum(any(e.geometry().centroid().within(g) for g in emprises)
                   for e in entites)
    print(f"  centrés dans une école ou un restaurant : {suspects}")

print("8. Écriture")
couches.update({
    "roads_buffer_50m_dissolved": tampon_routes,
    "schools_buffer_1km": tampon_ecoles,
    "restaurants_buffer_500m_dissolved": tampon_restos,
    "road_school_buffers_intersect": zone,
    "well_located_houses": bien_situes,
    "houses_restaurants_500m": proches_restos,
    "solution": solution,
})
final = chemin(cfg, "resultats")
final.parent.mkdir(parents=True, exist_ok=True)
provisoire = final.with_name(final.stem + ".tmp.gpkg")
provisoire.unlink(missing_ok=True)
for nom, couche in couches.items():
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "GPKG"
    options.layerName = nom
    options.layerOptions = ["GEOMETRY_NAME=geom"]
    options.actionOnExistingFile = (QgsVectorFileWriter.CreateOrOverwriteLayer
                                    if provisoire.exists()
                                    else QgsVectorFileWriter.CreateOrOverwriteFile)
    erreur = QgsVectorFileWriter.writeAsVectorFormatV3(
        couche, str(provisoire), projet.transformContext(), options)
    if erreur[0] != QgsVectorFileWriter.NoError:
        sys.exit(f"ARRÊT : écriture de {nom} : {erreur[1]}")

# Relecture indépendante avec OGR avant de remplacer le résultat précédent.
base = ogr.Open(str(provisoire))
for nom, couche in couches.items():
    n = base.GetLayerByName(nom).GetFeatureCount()
    if n != couche.featureCount():
        sys.exit(f"ARRÊT : {nom} relue avec {n} entités au lieu de {couche.featureCount()}")
base = None
try:
    os.replace(provisoire, final)
except PermissionError:
    sys.exit(f"ARRÊT : {final.name} est utilisé. Fermez QGIS puis relancez.")
print(f"  {len(couches)} couches écrites dans {cfg['chemins']['resultats']}")
