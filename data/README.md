# Données

| Fichier | Couches utilisées | SCR |
|---|---|---|
| `training_data.gpkg` (2,2 Mo) | `buildings` (4 708), `roads` (717), `schools` (4), `restaurants` (11) | EPSG:4326 |
| `landuse.sqlite` (5,6 Mo) | `landuse` (62) | EPSG:4326 |

`training_data.gpkg` contient aussi `landuse_34S`, une reprojection faite pendant l'exercice. Le pipeline ne la lit pas : il la recalcule depuis `landuse.sqlite`.

## Source et licence

Les fichiers viennent du dépôt [QGIS-Training-Data](https://github.com/qgis/QGIS-Training-Data) (dossier `exercise_data`), distribué sous GPL v2. Ils contiennent des données OpenStreetMap :

> © les contributeurs d'OpenStreetMap. Données disponibles sous [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

La licence MIT du dépôt **ne s'applique pas** à ces fichiers, ni aux bases qui en dérivent (`output/vector_analysis.gpkg`). Si vous les redistribuez, conservez cette mention et la licence ODbL.
