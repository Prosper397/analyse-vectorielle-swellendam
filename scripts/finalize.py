"""Étape 2/3 : crée le projet QGIS, la carte finale et les vues d'étape."""
import shutil
import sys

from commun import charger_config, chemin, demarrer_qgis, ouvrir
from osgeo import gdal
from qgis.core import (
    Qgis,
    QgsApplication,
    QgsCoordinateReferenceSystem,
    QgsFillSymbol,
    QgsLayoutExporter,
    QgsLayoutItemLabel,
    QgsLayoutItemLegend,
    QgsLayoutItemMap,
    QgsLayoutItemPicture,
    QgsLayoutItemScaleBar,
    QgsLayoutPoint,
    QgsLineSymbol,
    QgsMapRendererParallelJob,
    QgsMapSettings,
    QgsPrintLayout,
    QgsProject,
    QgsRasterLayer,
    QgsRectangle,
    QgsReferencedRectangle,
    QgsSingleSymbolRenderer,
    QgsTextFormat,
    QgsUnitTypes,
)
from qgis.PyQt.QtCore import QRectF, QSize
from qgis.PyQt.QtGui import QColor, QFont

cfg = charger_config()
app = demarrer_qgis()
S, T = cfg["seuils"], cfg["traitement"]
GPKG = chemin(cfg, "resultats")
SCR = QgsCoordinateReferenceSystem.fromEpsgId(T["epsg"])


def surface(couleur, contour="0,0,0,0", largeur="0"):
    return QgsFillSymbol.createSimple(
        {"color": couleur, "outline_color": contour, "outline_width": largeur})


# Table, symbole, filtre, visible à l'ouverture. Ordre : du dessus vers le dessous.
COUCHES = [
    ("solution", surface("#c0392b", "#7b1f14", "0.05"), "", True),
    ("restaurants_34S", surface("#e67e22", "#7a3e00", "0.3"), "", True),
    ("schools_34S", surface("#2471a3", "#123a55", "0.3"), "", True),
    ("restaurants_buffer_500m_dissolved", surface("0,0,0,0", "#e67e22", "0.5"), "", True),
    ("schools_buffer_1km", surface("0,0,0,0", "#2471a3", "0.5"), "", True),
    ("roads_34S", QgsLineSymbol.createSimple({"color": "#777777", "width": "0.25"}),
     T["filtre_routes"], True),
    ("houses_restaurants_500m", surface("#fdae61"), f'"AREA" > {S["surface_min_m2"]}', False),
    ("well_located_houses", surface("#f2c94c"), "", False),
    ("buildings_34S", surface("#9aa0a6"), "", False),
    ("road_school_buffers_intersect", surface("#b9d7ea"), "", False),
    ("roads_buffer_50m_dissolved", surface("#e3e7ea"), "", False),
    ("landuse_34S", surface("#dfe8d5", "#9db08a", "0.1"), "", False),
]

projet = QgsProject.instance()
projet.setTitle("Analyse vectorielle - Swellendam")
projet.setCrs(SCR)
projet.setEllipsoid(T["ellipsoide"])
projet.setAreaUnits(QgsUnitTypes.AreaSquareMeters)
projet.setDistanceUnits(QgsUnitTypes.DistanceMeters)
projet.setFilePathStorage(Qgis.FilePathType.Relative)

racine = projet.layerTreeRoot()
couches = {}
for table, symbole, filtre, visible in COUCHES:
    couche = ouvrir(GPKG, table, filtre)
    couche.setRenderer(QgsSingleSymbolRenderer(symbole))
    projet.addMapLayer(couche, False)
    racine.addLayer(couche).setItemVisibilityChecked(visible)
    couches[table] = couche

fond = QgsRasterLayer(
    "type=xyz&url=https://tile.openstreetmap.org/%7Bz%7D/%7Bx%7D/%7By%7D.png&zmax=19&zmin=0",
    "OpenStreetMap", "wms")
fond.serverProperties().setAttribution("© contributeurs OpenStreetMap")
projet.addMapLayer(fond, False)
racine.addLayer(fond).setItemVisibilityChecked(False)

emprise = QgsRectangle(couches["schools_buffer_1km"].extent())
emprise.scale(1.08)
projet.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(emprise, SCR))
if not projet.write(str(chemin(cfg, "projet"))):
    sys.exit(f"ARRÊT : écriture du projet : {projet.error()}")
print(f"  projet : {cfg['chemins']['projet']}")

# --- Carte finale -----------------------------------------------------------
# Les noms lisibles sont donnés après l'enregistrement : le projet garde ceux des tables.
LEGENDE = [
    ("solution", f"Solution ({couches['solution'].featureCount()} bâtiments)"),
    ("restaurants_34S", "Restaurants"),
    ("schools_34S", "Écoles"),
    ("restaurants_buffer_500m_dissolved", f"Tampon restaurants {S['distance_restaurant_m']} m"),
    ("schools_buffer_1km", f"Tampon écoles {S['distance_ecole_m']} m"),
    ("roads_34S", "Routes retenues"),
    ("roads_buffer_50m_dissolved", f"Tampon routes {S['distance_route_m']} m"),
]
for table, nom in LEGENDE:
    couches[table].setName(nom)
affichees = [couches[t] for t, _ in LEGENDE]

page = QgsPrintLayout(projet)
page.initializeDefaults()


def texte(contenu, x, y, largeur, hauteur, taille, gras=False):
    item = QgsLayoutItemLabel(page)
    item.setText(contenu)
    fmt = QgsTextFormat()
    fmt.setFont(QFont("Arial"))
    fmt.setSize(taille)
    fmt.setForcedBold(gras)
    item.setTextFormat(fmt)
    page.addLayoutItem(item)
    item.attemptSetSceneRect(QRectF(x, y, largeur, hauteur))


texte("Swellendam : bâtiments répondant aux critères de localisation et de surface",
      8, 7, 280, 10, 16, gras=True)

carte = QgsLayoutItemMap(page)
page.addLayoutItem(carte)
carte.attemptSetSceneRect(QRectF(8, 20, 205, 180))
carte.setCrs(SCR)
carte.setLayers(affichees)
carte.zoomToExtent(emprise)
carte.setFrameEnabled(True)

legende = QgsLayoutItemLegend(page)
legende.setTitle("Légende")
legende.setLinkedMap(carte)
legende.setAutoUpdateModel(False)
page.addLayoutItem(legende)
legende.attemptMove(QgsLayoutPoint(217, 20))
groupe = legende.model().rootGroup()
groupe.removeAllChildren()
for couche in affichees:
    groupe.addLayer(couche)

nord = QgsLayoutItemPicture(page)
nord.setPicturePath(QgsApplication.pkgDataPath() + "/svg/arrows/NorthArrow_02.svg")
page.addLayoutItem(nord)
nord.attemptSetSceneRect(QRectF(217, 122, 20, 22))

echelle = QgsLayoutItemScaleBar(page)
echelle.setStyle("Single Box")
echelle.setLinkedMap(carte)
echelle.setUnits(QgsUnitTypes.DistanceMeters)
echelle.setUnitLabel("m")
echelle.setUnitsPerSegment(250)
echelle.setNumberOfSegments(4)
echelle.setNumberOfSegmentsLeft(0)
page.addLayoutItem(echelle)
echelle.attemptMove(QgsLayoutPoint(217, 150))

texte(f"SCR : {SCR.authid()} (WGS 84 / UTM 34S)\n"
      "Données : © contributeurs OpenStreetMap,\nvia QGIS Training Data\n"
      f"Réalisation : QGIS {Qgis.QGIS_VERSION.split('-')[0]}", 217, 172, 74, 28, 8)

reglages = QgsLayoutExporter.ImageExportSettings()
reglages.dpi = 200
png = chemin(cfg, "carte")
png.unlink(missing_ok=True)
# GDAL tente de géoréférencer le PNG, ce que ce format ne permet pas : message sans effet.
gdal.PushErrorHandler("CPLQuietErrorHandler")
resultat = QgsLayoutExporter(page).exportToImage(str(png), reglages)
gdal.PopErrorHandler()
if resultat != QgsLayoutExporter.Success:
    sys.exit("ARRÊT : export de la carte")
shutil.copyfile(png, chemin(cfg, "carte_rapport"))
print(f"  carte : {cfg['chemins']['carte']} (copiée dans rapport/)")

# --- Vues d'étape pour docs/ ------------------------------------------------
VUES = {
    "01_tampons": ["restaurants_34S", "schools_34S", "restaurants_buffer_500m_dissolved",
                   "schools_buffer_1km", "roads_34S", "roads_buffer_50m_dissolved"],
    "02_extraction": ["well_located_houses", "buildings_34S",
                      "road_school_buffers_intersect"],
    "03_solution": ["solution", "restaurants_buffer_500m_dissolved", "schools_buffer_1km",
                    "buildings_34S"],
}
dossier = chemin(cfg, "captures")
dossier.mkdir(parents=True, exist_ok=True)
for nom, tables in VUES.items():
    vue = QgsMapSettings()
    vue.setDestinationCrs(SCR)
    vue.setExtent(emprise)
    vue.setOutputSize(QSize(1000, 900))
    vue.setBackgroundColor(QColor("white"))
    vue.setLayers([couches[t] for t in tables])
    rendu = QgsMapRendererParallelJob(vue)
    rendu.start()
    rendu.waitForFinished()
    if not rendu.renderedImage().save(str(dossier / f"{nom}.png")):
        sys.exit(f"ARRÊT : export de {nom}")
print(f"  vues d'étape : {cfg['chemins']['captures']}")
