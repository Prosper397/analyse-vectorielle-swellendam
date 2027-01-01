# Analyse vectorielle — Swellendam

[![QGIS 3.44+](https://img.shields.io/badge/QGIS-3.44%2B-589632?logo=qgis&logoColor=white)](https://qgis.org)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![Code : MIT](https://img.shields.io/badge/Code-MIT-blue)](LICENSE)
[![Données : ODbL](https://img.shields.io/badge/Donn%C3%A9es-ODbL%201.0-orange)](data/README.md)

Quels bâtiments de Swellendam (Afrique du Sud) un agent immobilier peut-il proposer à un client qui veut vivre près d'une école, d'un restaurant et d'une route principale ? Cette analyse multicritère sous QGIS en retient **994 sur 4 708**. Une seule commande la reproduit à partir des données brutes.

![Carte des 994 bâtiments retenus à Swellendam](output/carte_solution.png)

## Les cinq critères

| # | Critère | Traduction dans l'analyse |
|---|---|---|
| 1 | Être dans Swellendam, en zone résidentielle | Inclusion dans `landuse = residential`, contrôlée après calcul |
| 2 | Être à moins de 1 km d'une école | Tampon de 1 000 m |
| 3 | Mesurer plus de 100 m² | `"AREA" > 100` |
| 4 | Être à moins de 50 m d'une route principale | Filtre sur `highway`, puis tampon de 50 m |
| 5 | Être à moins de 500 m d'un restaurant | Tampon de 500 m |

## Chaîne de traitement

```mermaid
flowchart LR
    R[Routes] --> F[Filtre highway] --> TR[Tampon 50 m]
    E[Écoles] --> TE[Tampon 1 km]
    TR --> I[Intersection]
    TE --> I
    I --> X1[Extraction par localisation]
    B[Bâtiments] --> X1
    X1 --> X2[Extraction par localisation]
    RE[Restaurants] --> TS[Tampon 500 m] --> X2
    X2 --> A[Surface AREA] --> S([Solution : AREA > 100 m²])
```

Toutes les distances sont calculées en mètres, en EPSG:32734 (WGS 84 / UTM zone 34S). Le [schéma détaillé](docs/chaine_traitement.md) donne les outils, les paramètres et une vue de chaque étape.

## Résultats clés

| Étape | Bâtiments | Part |
|---|---:|---:|
| Départ | 4 708 | 100 % |
| Près d'une route et d'une école | 3 285 | 69,8 % |
| Et près d'un restaurant | 1 245 | 26,4 % |
| **Et de plus de 100 m²** | **994** | **21,1 %** |

Les surfaces retenues vont de **100,18 à 4 725,09 m²**, avec une **médiane de 234,40 m²**. L'analyse complète se trouve dans le [rapport](rapport/rapport_swellendam.md).

## Limites

Les 994 entités sont des **bâtiments candidats**, pas des logements confirmés.

- **« Résidentiel » vient de l'occupation du sol.** Le critère repose sur `landuse`, qui décrit un quartier et non l'usage de chaque bâtiment. 918 des 994 bâtiments portent l'étiquette générique `building = yes`.
- **« Route principale » suit le filtre du cours.** Il écarte les pistes, sentiers, voies piétonnes et routes non classées, mais conserve 268 rues résidentielles et 87 voies de service. Avec les seuls grands axes, 245 des 994 bâtiments resteraient à moins de 50 m d'une route.
- **17 bâtiments ont un usage masqué.** Étiquetés `yes`, ils ont leur centre dans l'emprise d'une école (7) ou d'un restaurant (10). Ils sont **toujours comptés** dans les 994.
- **Les distances sont à vol d'oiseau**, et la couverture d'OpenStreetMap varie selon les zones.

## Installation et exécution

Il faut **QGIS 3.44 ou plus récent** (branche 3.x). Les scripts utilisent le Python fourni avec QGIS : aucun paquet n'est à installer avec `pip`.

```bash
git clone https://github.com/Prosper397/analyse-vectorielle-swellendam.git
cd analyse-vectorielle-swellendam
```

**Windows (invite de commandes)**

```bat
scripts\run_all.bat
```

Si QGIS n'est pas détecté, indiquez son dossier d'installation avant de relancer :

```bat
set "QGIS_ROOT=D:\QGIS"
```

**Linux, macOS ou Git Bash**

```bash
bash scripts/run_all.sh
```

Si le Python de QGIS n'est pas détecté, indiquez-le :

```bash
QGIS_PYTHON=/d/QGIS/bin/python-qgis-ltr.bat bash scripts/run_all.sh
```

La chaîne a été testée sous Windows 11 avec QGIS 3.44.15, mais pas sous Linux ni macOS.

Fermez `vector_analysis.qgz` dans QGIS avant l'exécution : les fichiers de `output/` sont remplacés. Pour seulement consulter le résultat, ouvrez `output/vector_analysis.qgz`.

### Changer les seuils

Les seuils, le filtre des routes et les chemins se règlent dans [`scripts/config.yaml`](scripts/config.yaml) :

```yaml
seuils:
  distance_route_m: 50
  distance_ecole_m: 1000
  distance_restaurant_m: 500
  surface_min_m2: 100
```

Le pipeline s'arrête si un nombre d'entités diffère du résultat de référence. Après un changement de seuil, passez donc `controles.actif` à `false`. Les noms de couches, comme `schools_buffer_1km`, restent fixes même si la distance change.

## Structure du dépôt

```text
├── README.md
├── LICENSE                       MIT, pour le code et les textes
├── data/
│   ├── README.md                 sources et licence des données
│   ├── training_data.gpkg        bâtiments, routes, écoles, restaurants
│   └── landuse.sqlite            occupation du sol
├── docs/
│   ├── chaine_traitement.md      schéma détaillé
│   └── captures/                 vue de chaque étape
├── output/
│   ├── vector_analysis.gpkg      toutes les couches calculées
│   ├── vector_analysis.qgz       projet QGIS
│   └── carte_solution.png
├── rapport/
│   ├── rapport_swellendam.md
│   └── carte_solution.png
└── scripts/
    ├── config.yaml               seuils, filtres et chemins
    ├── commun.py                 fonctions partagées
    ├── pipeline_swellendam.py    1. calcul des couches
    ├── finalize.py               2. projet QGIS, carte et vues
    ├── fix.py                    3. contrôle et correction du projet
    ├── run_all.bat               chaîne complète, Windows
    └── run_all.sh                chaîne complète, Linux, macOS, Git Bash
```

## Citer ce travail

```bibtex
@misc{swellendam2027,
  author = {{MIDOHUI Folly Prosper (IAI-TOGO)}},
  title  = {Analyse vectorielle — Swellendam},
  year   = {2027},
  url    = {https://github.com/Prosper397/analyse-vectorielle-swellendam}
}
```

Si vous réutilisez les données ou la carte, citez aussi **© les contributeurs d'OpenStreetMap**.

## Contribuer

Signalez une erreur ou proposez une idée dans une *issue*. Pour une modification, créez une branche, exécutez `run_all` jusqu'à `TERMINE`, puis ouvrez une *pull request*. Si les résultats changent, expliquez pourquoi et mettez à jour les valeurs attendues dans `config.yaml`.

## Licences et sources

- **Code et textes** : [MIT](LICENSE).
- **Données de `data/` et bases de `output/`** : © les contributeurs d'[OpenStreetMap](https://www.openstreetmap.org/copyright), sous [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Une base dérivée rendue publique doit rester sous ODbL.
- **Jeu d'exercices** : [QGIS-Training-Data](https://github.com/qgis/QGIS-Training-Data), dépôt distribué sous GPL v2.
- **Méthode** : [manuel d'exercices QGIS 3.44](https://docs.qgis.org/3.44/fr/docs/training_manual/vector_analysis/basic_analysis.html), module « Analyse vectorielle ».
