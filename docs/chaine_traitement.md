# Chaîne de traitement

```mermaid
flowchart TD
    subgraph Sources["Données brutes, EPSG:4326"]
        R[roads<br/>717]
        E[schools<br/>4]
        RE[restaurants<br/>11]
        B[buildings<br/>4 708]
        L[landuse<br/>62]
    end
    R -->|reprojection| R34[roads_34S]
    E -->|reprojection| E34[schools_34S]
    RE -->|reprojection| RE34[restaurants_34S]
    B -->|reprojection| B34[buildings_34S]
    L -->|reprojection| L34[landuse_34S]
    R34 -->|filtre highway : 466| F[Routes filtrées]
    F -->|tampon 50 m| TR[roads_buffer_50m_dissolved]
    E34 -->|tampon 1 000 m| TE[schools_buffer_1km]
    RE34 -->|tampon 500 m| TS[restaurants_buffer_500m_dissolved]
    TR --> I[road_school_buffers_intersect]
    TE --> I
    B34 --> W[well_located_houses<br/>3 285]
    I -->|intersecte| W
    W --> H[houses_restaurants_500m<br/>1 245]
    TS -->|intersecte| H
    H -->|AREA > 100| S([solution<br/>994])
    L34 -.->|contrôle : zone résidentielle| S
```

| Étape | Outil QGIS | Paramètres |
|---|---|---|
| Reprojection | `native:reprojectlayer` | EPSG:4326 vers EPSG:32734 |
| Filtre des routes | `native:extractbyexpression` | `"highway" NOT IN ('footway','path','unclassified','track') AND "highway" IS NOT NULL` |
| Tampons | `native:buffer` | 50, 1 000 et 500 m ; 5 segments par quart de cercle ; résultat dissous |
| Croisement des zones | `native:intersection` | Tampon routes × tampon écoles |
| Sélection des bâtiments | `native:extractbylocation` | Prédicat « intersecte », appliqué deux fois |
| Surface | `native:fieldcalculator` | `AREA = $area`, ellipsoïde WGS 84 |
| Solution | `native:extractbyexpression` | `"AREA" > 100` |

## Vues d'étape

Ces images sont produites par `scripts/finalize.py`. Données © les contributeurs d'OpenStreetMap.

### 1. Filtre et tampons

Routes retenues et leur tampon en gris, écoles en bleu, restaurants en orange.

![Tampons des routes, des écoles et des restaurants](captures/01_tampons.png)

### 2. Intersection et première extraction

Zone proche d'une route et d'une école en bleu clair, 3 285 bâtiments retenus en jaune, autres bâtiments en gris.

![Bâtiments proches d'une route et d'une école](captures/02_extraction.png)

### 3. Solution

994 bâtiments retenus en rouge, autres bâtiments en gris.

![Bâtiments de la solution finale](captures/03_solution.png)
