# Beauty Hub — Ingesta de Datos Neo4j

Sistema de recomendación de productos de maquillaje y skincare basado en un grafo Neo4j. Este repositorio corresponde únicamente a la ingesta de datos; el backend y el frontend se encuentran en repositorios separados.

---

## Dataset de origen

### Sephora Products — `product_info.csv`

**Fuente:** [Kaggle — Sephora Products and Skincare Reviews by nadyinky](https://www.kaggle.com/datasets/nadyinky/sephora-products-and-skincare-reviews)

Dataset de productos de Sephora con ingredientes, highlights de marketing y metadatos de variantes.

**Dimensiones:** 8,494 productos x 27 columnas

Las columnas utilizadas y su propósito:

| Columna | Uso |
|---|---|
| `product_name` | Nombre del nodo `Product` |
| `brand_name` | Nombre del nodo `Brand` |
| `primary_category` / `secondary_category` / `tertiary_category` | Mapeo a la categoría canónica del sistema |
| `price_usd` | Propiedad `price` del nodo `Product` |
| `rating` | Propiedad `rating` del nodo `Product`. Los ~3 % sin valor reciben un rating aleatorio gaussiano (μ=4.1, σ=0.4) |
| `size` | Se parsea con regex para extraer el valor en mL (`3.4 oz/ 100 mL` -> `100.0`) |
| `ingredients` | Lista de ingredientes en formato Python-list string; se parsea con `ast.literal_eval`, se limpia con INCI y se filtra a los 1,210 más frecuentes |
| `highlights` | Lista de badges de marketing; se usa para derivar `isVegan`, `isCrueltyFree`, `tags`, tipos de piel compatibles y acabado del producto |
| `variation_type` / `variation_value` | Cuando `variation_type = "Color"`, `variation_value` se usa como `shade` del producto |
| `limited_edition`, `new`, `online_only`, `out_of_stock`, `sephora_exclusive` | No se persisten — son atributos de inventario, no de producto |

### Columnas descartadas

Las columnas `value_price_usd`, `sale_price_usd`, `brand_id`, `loves_count`, `reviews`, `child_count`, `child_max_price`, `child_min_price`, `variation_desc` no se usan en la ingesta.

---

## Mapeo de categorías

Sephora usa una taxonomía de 3 niveles (primary / secondary / tertiary) con 9 categorías primarias, 41 secundarias y 161 terciarias. La función `map_category()` las traduce a las **20 categorías canónicas** del sistema.

Productos cuya combinación no encaja en ninguna categoría conocida (Tools & Brushes, Gifts, velas de Bath & Body) se descartan antes de asignarles un `productId`.

### Relación SUITABLE_FOR

`SUITABLE_FOR` (Product -> SkinType) **solo se emite** para productos en estas categorías:

```
Hidratante - Sérum - Limpiador - Mascarilla - Protector Solar
Contorno de Ojos - Exfoliante - Tónico - Base de Maquillaje - BB Cream
```

Las otras 10 categorías (Corrector, Labial, Champú, Perfume, etc.) no tienen esta relación porque no aplica preguntarse para qué tipo de piel es un labial o un perfume. Esto no afecta el mecanismo de recomendación: la traversal `User -> HAS_SKIN_TYPE -> SkinType <- SUITABLE_FOR <- Product` devuelve correctamente solo skincare y maquillaje de base.

Los tipos de piel compatibles se extraen de `highlights` cuando el producto los declara explícitamente (`"Best for Dry Skin"`, `"Best for Oily Skin"`, etc.). Si un producto no tiene ningún highlight de tipo de piel, se aplica el fallback `CATEGORY_SKINTYPE_DEFAULTS`, que asigna los tipos más representativos según la categoría.

### Derivación de `isVegan` e `isCrueltyFree`

Se detectan directamente en `highlights`:
- `"Vegan"` -> `isVegan = true`
- `"Cruelty-Free"` -> `isCrueltyFree = true`

### Tags

Solo los highlights presentes en la whitelist `TAG_MAP` se normalizan a kebab-case y se escriben en `Product.tags`. Ejemplos: `"Without Parabens"` -> `"paraben-free"`, `"Clean at Sephora"` -> `"clean-beauty"`.

---

## Selección de marcas

De las 304 marcas en el dataset se seleccionan las **150 con más productos**. Las marcas incluidas en `BRAND_METADATA` tienen su metadata curada (país, año de fundación, `isLuxury`, certificaciones). Las restantes reciben metadata genérica.

---

## Usuarios

96 usuarios en total (94 regulares + 2 admins).

| Campo | Descripción |
|---|---|
| `role` | `"admin"` o `"user"`. El loader usa este campo para asignar el segundo label `:Admin` en Neo4j mediante `FOREACH`. **No se persiste como propiedad del nodo.** |
| `isPremium` | `true` para los 2 admins y los primeros 20 usuarios regulares de la lista `USERNAMES`. El resto tiene `false`. `monthlyBudget` **no se carga en la ingesta** — se gestiona desde el panel Admin para cubrir el requisito de agregar propiedades a N nodos en caliente. |

---

## Reseñas

Las relaciones `REVIEWED` se generan sobre un **subconjunto aleatorio del 35 % de los productos** (no sobre todos). Cada reseña se samplea de un banco de comentarios organizado en tres tiers de sentimiento:

| Tier | Peso | Rango de rating |
|---|---|---|
| Positivo | 60 % | 4.0 – 5.0 |
| Neutral | 25 % | 2.8 – 3.9 |
| Negativo | 15 % | 1.0 – 2.7 |

Primero se elige el tier probabilísticamente, luego se samplea el rating dentro del rango del tier con distribución gaussiana, y finalmente se escoge un comentario del pool de ese tier. Esto garantiza que el texto del comentario y el rating siempre sean coherentes entre sí. Algunas reseñas tienen solo rating sin comentario (`None` en el pool).

---

## CSVs de salida

Generados en `/output` por `generate_csvs.py` y cargados al grafo por `load_graph.py`.

### Nodos

| Archivo | Nodo |
|---|---|
| `products.csv` | `Product` |
| `brands.csv` | `Brand` |
| `ingredients.csv` | `Ingredient` |
| `categories.csv` | `Category` |
| `skintypes.csv` | `SkinType` |
| `skinconcerns.csv` | `SkinConcern` |
| `users.csv` | `User` |
| `routines.csv` | `Routine` |

### Relaciones

| Archivo | Relación | Dirección |
|---|---|---|
| `rel_product_brand.csv` | `BELONGS_TO` | Product -> Brand |
| `rel_product_category.csv` | `HAS_CATEGORY` | Product -> Category |
| `rel_product_ingredient.csv` | `CONTAINS` | Product -> Ingredient |
| `rel_product_skintype.csv` | `SUITABLE_FOR` | Product -> SkinType |
| `rel_product_skinconcern.csv` | `TARGETS` | Product -> SkinConcern |
| `rel_user_skintype.csv` | `HAS_SKIN_TYPE` | User -> SkinType |
| `rel_user_concern.csv` | `HAS_CONCERN` | User -> SkinConcern |
| `rel_user_product_reviewed.csv` | `REVIEWED` | User -> Product |
| `rel_user_product_favorited.csv` | `FAVORITED` | User -> Product |
| `rel_user_routine.csv` | `HAS_ROUTINE` | User -> Routine |
| `rel_routine_product.csv` | `INCLUDES` | Routine -> Product |

---

## PageRank

`pageRankScore` se inicializa en `0.0` al cargar cada nodo `Product`. El cálculo real se ejecuta con `pagerank.py`, que usa NetworkX localmente y escribe los scores de vuelta a Neo4j sin depender de GDS.

```bash
pip install networkx
python pagerank.py
```

El script construye un grafo dirigido con las relaciones `REVIEWED` (peso 1.0) y `FAVORITED` (peso 1.5), corre `nx.pagerank(alpha=0.85, max_iter=20)` y actualiza `pageRankScore` en cada nodo `Product`.
