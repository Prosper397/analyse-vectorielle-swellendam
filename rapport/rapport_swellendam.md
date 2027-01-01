# Analyse vectorielle multicritère sous QGIS

## Recherche de propriétés résidentielles à Swellendam (Afrique du Sud)

| | |
|---|---|
| **Auteur** | MIDOHUI Folly Prosper |
| **Formation** | IAI-TOGO — Cours SIG — Enseignant : M. DJAGRE |
| **Date** | 1er janvier 2027 |
| **Contexte** | Manuel d'exercices QGIS 3.44, module « Analyse vectorielle » |
| **Logiciels** | QGIS 3.44 (PyQGIS), GDAL/OGR |
| **Livrables** | `vector_analysis.qgz`, `vector_analysis.gpkg`, `training_data.gpkg` |

---

## 1. Introduction

Ce projet cherche à identifier, à partir de données géographiques libres, les propriétés résidentielles de Swellendam qui satisfont simultanément cinq critères :

1. être situées dans Swellendam ;
2. se trouver à moins de 1 km d'une école, à vol d'oiseau ;
3. avoir une surface supérieure à 100 m² ;
4. se trouver à moins de 50 m d'une route principale ;
5. se trouver à moins de 500 m d'un restaurant.

La démarche suit les quatre étapes classiques d'une étude SIG :

1. **Poser le problème** : traduire le besoin en critères spatiaux et attributaires mesurables.
2. **Acquérir et préparer les données** : les charger, les filtrer et les reprojeter.
3. **Analyser** : enchaîner les géotraitements.
4. **Présenter et critiquer les résultats** : carte, statistiques et limites.

## 2. Données et préparation

### 2.1 Sources

Les données proviennent du jeu d'exercices de QGIS, issu d'OpenStreetMap (OSM).

| Couche | Source | Entités | Rôle |
|---|---|---:|---|
| `buildings` | `training_data.gpkg` | 4 708 | Bâtiments à évaluer |
| `roads` | `training_data.gpkg` | 717 | Critère 4 |
| `schools` | `training_data.gpkg` | 4 | Critère 2 |
| `restaurants` | `training_data.gpkg` | 11 | Critère 5 |
| `landuse` | `landuse.sqlite` | 62 | Critère 1 et caractère résidentiel |

### 2.2 Système de coordonnées

Les couches d'origine sont en EPSG:4326, dont l'unité est le degré. Elles ont été reprojetées en **EPSG:32734 (WGS 84 / UTM zone 34S)**, dont l'unité est le mètre. Cette projection convient à Swellendam, située vers 20,4° E, et permet d'exprimer directement les distances en mètres. Les couches obtenues portent le suffixe `_34S`.

### 2.3 Filtre des routes

```sql
"highway" NOT IN ('footway','path','unclassified','track') AND "highway" IS NOT NULL
```

Ce filtre retient **466 routes sur 717**. Il écarte 133 pistes (`track`), 76 routes non classées (`unclassified`), 32 sentiers (`path`) et 10 voies piétonnes (`footway`).

## 3. Méthodologie

### 3.1 Chaîne de traitement

```text
roads_34S (filtrée) ──► tampon 50 m ──┐
                                      ├─► intersection ──► road_school_buffers_intersect
schools_34S ──────────► tampon 1 km ──┘                               │
                                                                      ▼
buildings_34S ───────────────────────► extraction par localisation ──► well_located_houses
                                                                      │
restaurants_34S ──────► tampon 500 m ─► extraction par localisation ──► houses_restaurants_500m
                                                                      │
                                       champ AREA, puis "AREA" > 100 ──► solution
```

### 3.2 Outils utilisés

| Outil | Fonction | Paramètres |
|---|---|---|
| `native:buffer` | Crée une zone à distance donnée autour des entités | 50 m, 1 000 m et 500 m ; 5 segments par quart de cercle ; résultat dissous |
| `native:intersection` | Découpe une couche par une autre et conserve la partie commune | Tampon routes × tampon écoles |
| `native:extractbylocation` | Sélectionne des entités selon leur relation spatiale, sans modifier leur géométrie | Prédicat « intersecte », appliqué deux fois |
| `native:fieldcalculator` | Crée un champ à partir d'une expression | `AREA` = `$area`, type décimal |
| `native:extractbyexpression` | Extrait les entités qui vérifient une condition attributaire | Seuil de 100 m² sur `AREA` |

La **dissolution** fusionne les tampons qui se chevauchent : chaque couche de tampon ne contient plus qu'une entité, ce qui simplifie les croisements suivants.

La fonction `$area` calcule la surface sur l'ellipsoïde du projet (WGS 84), en mètres carrés.

### 3.3 Automatisation et vérification

La chaîne finale a été exécutée par un script **PyQGIS**, d'abord sur une copie des données, puis sur les fichiers du projet après sauvegarde. Le script contrôle le nombre d'entités à chaque étape et s'arrête en cas d'écart. Les comptes ont ensuite été relus avec **`ogrinfo` (GDAL/OGR)**. Cette automatisation rend le traitement reproductible et garde la trace de chaque paramètre.

## 4. Résultats

### 4.1 Sélection progressive

| Étape | Couche | Bâtiments | Part du total |
|---|---|---:|---:|
| Départ | `buildings_34S` | 4 708 | 100 % |
| Routes et écoles | `well_located_houses` | 3 285 | 69,8 % |
| Restaurants | `houses_restaurants_500m` | 1 245 | 26,4 % |
| Surface > 100 m² | **`solution`** | **994** | **21,1 %** |

La proximité d'un restaurant est le critère le plus sélectif de la chaîne : elle écarte 2 040 bâtiments, contre 251 pour la surface.

### 4.2 Carte finale

![Carte des 994 bâtiments retenus à Swellendam](carte_solution.png)

*Figure 1. Bâtiments retenus, tampons et routes filtrées. Données © contributeurs OpenStreetMap.*

Les bâtiments retenus se concentrent dans le centre de Swellendam, où se recoupent les trois tampons. Le sud de la zone, pourtant proche d'une école, est exclu faute de restaurant recensé à moins de 500 m.

### 4.3 Surfaces des bâtiments retenus

Le champ `AREA` ne contient aucune valeur NULL.

| Minimum | 1er quartile | Médiane | Moyenne | 3e quartile | Maximum |
|---:|---:|---:|---:|---:|---:|
| 100,18 m² | 164,49 m² | 234,40 m² | 290,79 m² | 327,23 m² | 4 725,09 m² |

| Classe de surface | Bâtiments | Part |
|---|---:|---:|
| 100 à 150 m² | 186 | 18,7 % |
| 150 à 200 m² | 192 | 19,3 % |
| 200 à 300 m² | 310 | 31,2 % |
| 300 à 500 m² | 242 | 24,3 % |
| 500 à 1 000 m² | 45 | 4,5 % |
| 1 000 m² et plus | 19 | 1,9 % |

La moyenne dépasse la médiane, car quelques très grands bâtiments la tirent vers le haut. Le plus grand est étiqueté `retail` : il s'agit donc d'un commerce, et non d'un logement.

## 5. Discussion et limites

> **Limite principale.** Les 994 entités sont des **bâtiments candidats**, et non des logements confirmés.

### 5.1 La notion de « résidentiel »

Le caractère résidentiel est déduit de l'occupation du sol (`landuse = residential`), et non d'une étiquette `building = residential`. La chaîne ne comporte pas de filtre sur `landuse` : la condition a été contrôlée après coup. Les 994 bâtiments sont entièrement inclus dans le polygone résidentiel nommé « Swellendam », ce qui valide aussi le critère 1.

Ce polygone décrit toutefois un quartier, et non l'usage de chaque bâtiment :

| Étiquette `building` | Bâtiments | Part |
|---|---:|---:|
| `yes` (générique) | 918 | 92,4 % |
| `house` | 67 | 6,7 % |
| Autres : 4 `retail`, 2 `church`, 1 `commercial`, 1 `telephone_exchange`, 1 `roof` | 9 | 0,9 % |

De plus, 17 bâtiments étiquetés `yes` ont leur centre dans l'emprise d'une école (7) ou d'un restaurant (10). L'étiquette générique masque donc des usages non résidentiels.

### 5.2 La notion de « route principale »

Le filtre suit la leçon, mais son interprétation est large : il conserve 268 rues `residential` et 87 voies `service`. Avec les seules classes `trunk`, `trunk_link`, `primary`, `secondary` et `tertiary`, 245 des 994 bâtiments resteraient à moins de 50 m d'une route. Le résultat dépend donc fortement de cette définition.

### 5.3 La précision des tampons

- **Approximation des arcs.** Avec 5 segments par quart de cercle, le tampon est légèrement plus petit que le cercle théorique. L'écart maximal est d'environ 0,6 m à 50 m, 6 m à 500 m et 12 m à 1 km.
- **Prédicat « intersecte ».** Un bâtiment est retenu dès qu'une partie touche la zone. Sur les 994 bâtiments, 871 sont entièrement inclus dans les trois tampons.
- **Distance à vol d'oiseau.** Elle est mesurée depuis l'emprise des écoles et sous-estime la distance réelle à pied. Une analyse de réseau serait plus réaliste.

### 5.4 La qualité des données

La couverture d'OpenStreetMap varie selon les zones. Un restaurant, une école ou un bâtiment absent de la base fausse la sélection sans produire d'erreur visible. Enfin, un bâtiment n'est pas une propriété au sens cadastral : `AREA` mesure l'emprise au sol, et non la parcelle ou la surface habitable.

## 6. Retour d'expérience

| Erreur | Détection | Correction |
|---|---|---|
| Tampon routes calculé à **10 m** au lieu de 50 m, malgré son nom `roads_buffer_50m` | Emprise du tampon anormale, puis historique des traitements | Nouveau calcul à 50 m |
| Filtre des routes **non appliqué** avant le tampon | 717 routes au lieu de 466 | Filtre appliqué avant le tampon |
| **Erreur de syntaxe** sur le filtre `"AREA" > 100` | Message d'erreur de QGIS | Ancien filtre remplacé, et non complété |

Les deux premières erreurs ont eu un effet majeur sur les résultats :

| Couche | Avant correction | Après correction |
|---|---:|---:|
| `well_located_houses` | 1 124 | 3 285 |
| `houses_restaurants_500m` | 377 | 1 245 |

La troisième s'explique vraisemblablement par la concaténation du nouveau filtre avec l'ancien : la saisie `"AREA" >= 100"AREA" > 100` reproduit bien une erreur de syntaxe.

> **Enseignements**
> - Le nom d'une couche ne prouve pas son contenu : il faut vérifier les paramètres dans l'historique.
> - Compter les entités après chaque étape révèle rapidement un filtre oublié.
> - Un filtre de couche masque des entités sans les supprimer de la base.
> - Il faut sauvegarder les données avant tout nouveau calcul.

## 7. Conclusion

L'analyse retient **994 bâtiments sur 4 708**, soit 21,1 %, qui satisfont les critères de localisation et de surface. Elle montre qu'un enchaînement de géotraitements simples répond à une question concrète, à condition de maîtriser les unités, l'ordre des opérations et les paramètres.

Ce résultat constitue une présélection. Pour l'affiner, il faudrait exclure les usages non résidentiels connus, croiser les bâtiments avec le cadastre, calculer les distances sur le réseau routier et contrôler un échantillon sur le terrain.

## 8. Auto-évaluation

**Q1. Pourquoi un tampon de « 50 » sur une couche en EPSG:4326 serait-il faux ?**
L'unité de ce système est le degré. La valeur 50 serait donc interprétée comme 50 degrés, soit plusieurs milliers de kilomètres. De plus, un degré de longitude n'a pas la même longueur au sol selon la latitude. Il faut donc d'abord reprojeter la couche dans un système métrique comme EPSG:32734.

**Q2. Pourquoi filtrer les routes avant le tampon, et non après ?**
Le tampon dissous fusionne toutes les routes en une seule entité, et il devient impossible de distinguer leurs types. Sans filtre préalable, les abords des pistes et des sentiers seraient inclus à tort.

**Q3. Quelle différence entre Intersection et Extraire par localisation ? Pourquoi la seconde pour les bâtiments ?**
*Intersection* crée de nouvelles géométries, découpées selon la zone commune. *Extraire par localisation* sélectionne des entités entières sans les modifier. Pour les bâtiments, la seconde s'impose : un découpage réduirait la surface de ceux situés en bordure de zone et fausserait le critère des 100 m².

## 9. Annexes

### Annexe A. Couches de `vector_analysis.gpkg` utilisées

| Couche | Entités | Contenu |
|---|---:|---|
| `buildings_34S` | 4 708 | Bâtiments reprojetés |
| `roads_34S` | 717 (466 filtrées) | Routes reprojetées |
| `schools_34S` | 4 | Écoles reprojetées |
| `restaurants_34S` | 11 | Restaurants reprojetés |
| `roads_buffer_50m_dissolved` | 1 | Tampon routes, 50 m |
| `schools_buffer_1km` | 1 | Tampon écoles, 1 km, dissous |
| `restaurants_buffer_500m_dissolved` | 1 | Tampon restaurants, 500 m |
| `road_school_buffers_intersect` | 1 | Intersection routes × écoles |
| `well_located_houses` | 3 285 | Bâtiments proches d'une route et d'une école |
| `houses_restaurants_500m` | 1 245 (994 filtrées) | Idem, proches d'un restaurant |
| `solution` | 994 | Résultat final |

### Annexe B. Expressions

```sql
-- Filtre des routes : 466 entités sur 717
"highway" NOT IN ('footway','path','unclassified','track') AND "highway" IS NOT NULL

-- Calcul du champ AREA
$area

-- Filtre de surface : 994 entités sur 1 245
"AREA" > 100
```

### Annexe C. Commandes

Extrait simplifié du traitement PyQGIS :

```python
tampon = processing.run("native:buffer", {
    "INPUT": routes_filtrees, "DISTANCE": 50, "SEGMENTS": 5,
    "DISSOLVE": True, "OUTPUT": "memory:"})["OUTPUT"]

zone = processing.run("native:intersection", {
    "INPUT": tampon, "OVERLAY": tampon_ecoles,
    "OUTPUT": "memory:"})["OUTPUT"]

bien_situes = processing.run("native:extractbylocation", {
    "INPUT": batiments, "PREDICATE": [0],   # 0 = intersecte
    "INTERSECT": zone, "OUTPUT": "memory:"})["OUTPUT"]
```

Vérification avec GDAL/OGR :

```bash
ogrinfo -ro -so -where '"AREA" > 100' vector_analysis.gpkg houses_restaurants_500m
# Feature Count: 994
```

### Références

- QGIS Project, *Manuel d'exercices QGIS 3.44*, module « Analyse vectorielle » : <https://docs.qgis.org/3.44/fr/docs/training_manual/vector_analysis/basic_analysis.html>
- Données © contributeurs OpenStreetMap, licence ODbL : <https://www.openstreetmap.org/copyright>
