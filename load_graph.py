"""
Beauty Hub — Neo4j Graph Loader
CC3089 Base de Datos 2, Proyecto No. 2
"""
import csv
import os
import time
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase

BASE = Path(__file__).parent
OUT = BASE / "output"

load_dotenv(BASE / ".env")

def load_credentials():
    uri = os.getenv("NEO4J_URI")
    username = os.getenv("NEO4J_USERNAME")
    password = os.getenv("NEO4J_PASSWORD")
    if not all([uri, username, password]):
        raise ValueError("Missing NEO4J_URI, NEO4J_USERNAME or NEO4J_PASSWORD in .env")
    return uri, username, password

# Helpers
def read_csv(filename):
    with open(OUT / filename, encoding="utf-8") as f:
        return list(csv.DictReader(f))

def run(session, query, params=None, label=""):
    start = time.time()
    result = session.run(query, params or {})
    summary = result.consume()
    elapsed = time.time() - start
    c = summary.counters
    print(f"  {label:45s} | nodes+:{c.nodes_created:>5} rel+:{c.relationships_created:>5} "
          f"props:{c.properties_set:>6} | {elapsed:.1f}s")

def batch_run(session, query, rows, batch_size=500, label=""):
    total_rows = len(rows)
    total_created_nodes = 0
    total_created_rels = 0
    total_props = 0
    start = time.time()
    for i in range(0, total_rows, batch_size):
        batch = rows[i:i+batch_size]
        result = session.run(query, {"rows": batch})
        s = result.consume().counters
        total_created_nodes += s.nodes_created
        total_created_rels += s.relationships_created
        total_props += s.properties_set
    elapsed = time.time() - start
    print(f"  {label:45s} | nodes+:{total_created_nodes:>5} rel+:{total_created_rels:>5} "
          f"props:{total_props:>6} | {elapsed:.1f}s ({total_rows} rows)")


# Al usar el constraint sobre una propiedad en especifico, automaticamente genera un indice
# entonces a la proxima si se hace un merge, se agiliza la consulta en vez de hacer un full scan
CONSTRAINTS = [
    "CREATE CONSTRAINT product_id IF NOT EXISTS FOR (p:Product) REQUIRE p.productId IS UNIQUE",
    "CREATE CONSTRAINT brand_name IF NOT EXISTS FOR (b:Brand) REQUIRE b.name IS UNIQUE",
    "CREATE CONSTRAINT ingr_name IF NOT EXISTS FOR (i:Ingredient) REQUIRE i.name IS UNIQUE",
    "CREATE CONSTRAINT cat_name IF NOT EXISTS FOR (c:Category) REQUIRE c.name IS UNIQUE",
    "CREATE CONSTRAINT st_name IF NOT EXISTS FOR (s:SkinType) REQUIRE s.name IS UNIQUE",
    "CREATE CONSTRAINT sc_name IF NOT EXISTS FOR (s:SkinConcern) REQUIRE s.name IS UNIQUE",
    "CREATE CONSTRAINT user_name IF NOT EXISTS FOR (u:User) REQUIRE u.username IS UNIQUE",
    "CREATE CONSTRAINT routine_id IF NOT EXISTS FOR (r:Routine) REQUIRE r.routineId IS UNIQUE",
]

Q_PRODUCTS = """
UNWIND $rows AS r
MERGE (p:Product {productId: toInteger(r.productId)})
SET p.name = r.name,
    p.description = r.description,
    p.price = toFloat(r.price),
    p.size = CASE r.size WHEN '' THEN null ELSE toFloat(r.size) END,
    p.rating = toFloat(r.rating),
    p.isVegan = (r.isVegan = 'true'),
    p.isCrueltyFree = (r.isCrueltyFree = 'true'),
    p.tags = CASE r.tags WHEN '' THEN [] ELSE split(r.tags,'|') END,
    p.launchDate = date(r.launchDate),
    p.finish = CASE r.finish WHEN '' THEN null ELSE r.finish END,
    p.shade = CASE r.shade WHEN '' THEN null ELSE r.shade END,
    p.pageRankScore = 0.0
"""

Q_BRANDS = """
UNWIND $rows AS r
MERGE (b:Brand {name: r.name})
SET b.country = r.country,
    b.foundedYear = toInteger(r.foundedYear),
    b.isLuxury = (r.isLuxury = 'true'),
    b.certifications = CASE r.certifications WHEN '' THEN [] ELSE split(r.certifications,'|') END,
    b.description = r.description
"""

Q_INGREDIENTS = """
UNWIND $rows AS r
MERGE (i:Ingredient {name: r.name})
SET i.concentration = toFloat(r.concentration),
    i.benefits = CASE r.benefits WHEN '' THEN [] ELSE split(r.benefits,'|') END,
    i.warnings = CASE r.warnings WHEN '' THEN [] ELSE split(r.warnings,'|') END,
    i.phOptimal = r.phOptimal
"""

Q_CATEGORIES = """
UNWIND $rows AS r
MERGE (c:Category {name: r.name})
SET c.description = r.description,
    c.isForMakeup = (r.isForMakeup = 'true'),
    c.subcategories = CASE r.subcategories WHEN '' THEN [] ELSE split(r.subcategories,'|') END
"""

Q_SKINTYPES = """
UNWIND $rows AS r
MERGE (s:SkinType {name: r.name})
SET s.description = r.description,
    s.characteristics = CASE r.characteristics WHEN '' THEN [] ELSE split(r.characteristics,'|') END,
    s.recommendedRoutine = r.recommendedRoutine,
    s.avoidIngredients = CASE r.avoidIngredients WHEN '' THEN [] ELSE split(r.avoidIngredients,'|') END
"""

Q_SKINCONCERNS = """
UNWIND $rows AS r
MERGE (s:SkinConcern {name: r.name})
SET s.description = r.description,
    s.triggers = CASE r.triggers WHEN '' THEN [] ELSE split(r.triggers,'|') END,
    s.recommendedIngredients = CASE r.recommendedIngredients WHEN '' THEN [] ELSE split(r.recommendedIngredients,'|') END
"""

Q_USERS = """
UNWIND $rows AS r
MERGE (u:User {username: r.username})
SET u.email = r.email,
    u.password = r.password,
    u.age = toInteger(r.age),
    u.country = r.country,
    u.preferences = CASE r.preferences WHEN '' THEN [] ELSE split(r.preferences,'|') END,
    u.isPremium = (r.isPremium = 'true')
FOREACH (_ IN CASE WHEN r.role = 'admin' THEN [1] ELSE [] END | SET u:Admin)
"""

Q_ROUTINES = """
UNWIND $rows AS r
MERGE (rt:Routine {routineId: toInteger(r.routineId)})
SET rt.name = r.name,
    rt.timeOfDay = r.timeOfDay,
    rt.description = r.description,
    rt.skinFocus = r.skinFocus,
    rt.targetConcerns = CASE r.targetConcerns WHEN '' THEN [] ELSE split(r.targetConcerns,'|') END
"""

Q_BELONGS_TO = """
UNWIND $rows AS r
MATCH (p:Product {productId: toInteger(r.productId)})
MATCH (b:Brand {name: r.brandName})
MERGE (p)-[rel:BELONGS_TO]->(b)
SET rel.collectionName = CASE r.collectionName WHEN '' THEN null ELSE r.collectionName END,
    rel.isExclusive = (r.isExclusive = 'true'),
    rel.since = date(r.since)
"""

Q_HAS_CATEGORY = """
UNWIND $rows AS r
MATCH (p:Product {productId: toInteger(r.productId)})
MATCH (c:Category {name: r.categoryName})
MERGE (p)-[rel:HAS_CATEGORY]->(c)
SET rel.isBestseller = (r.isBestseller = 'true'),
    rel.ranking = toInteger(r.ranking),
    rel.addedAt = date(r.addedAt)
"""

Q_CONTAINS = """
UNWIND $rows AS r
MATCH (p:Product {productId: toInteger(r.productId)})
MATCH (i:Ingredient {name: r.ingredientName})
MERGE (p)-[rel:CONTAINS]->(i)
SET rel.percentage = toFloat(r.percentage),
    rel.position = toInteger(r.position),
    rel.isKeyIngredient = (r.isKeyIngredient = 'true'),
    rel.purpose = r.purpose
"""

Q_SUITABLE_FOR = """
UNWIND $rows AS r
MATCH (p:Product {productId: toInteger(r.productId)})
MATCH (s:SkinType {name: r.skinTypeName})
MERGE (p)-[rel:SUITABLE_FOR]->(s)
SET rel.efficacyScore = toFloat(r.efficacyScore),
    rel.dermatologistApproved = (r.dermatologistApproved = 'true'),
    rel.notes = CASE r.notes WHEN '' THEN null ELSE r.notes END
"""

Q_TARGETS = """
UNWIND $rows AS r
MATCH (p:Product {productId: toInteger(r.productId)})
MATCH (s:SkinConcern {name: r.concernName})
MERGE (p)-[rel:TARGETS]->(s)
SET rel.efficacyScore = toFloat(r.efficacyScore),
    rel.clinicallyTested = (r.clinicallyTested = 'true'),
    rel.resultsTimeWeeks = toInteger(r.resultsTimeWeeks)
"""

Q_HAS_SKIN_TYPE = """
UNWIND $rows AS r
MATCH (u:User {username: r.username})
MATCH (s:SkinType {name: r.skinTypeName})
MERGE (u)-[rel:HAS_SKIN_TYPE]->(s)
SET rel.confirmedAt = date(r.confirmedAt),
    rel.selfDiagnosed = (r.selfDiagnosed = 'true'),
    rel.sensitivity = r.sensitivity,
    rel.area = CASE r.area WHEN '' THEN null ELSE r.area END
"""

Q_HAS_CONCERN = """
UNWIND $rows AS r
MATCH (u:User {username: r.username})
MATCH (s:SkinConcern {name: r.concernName})
MERGE (u)-[rel:HAS_CONCERN]->(s)
SET rel.severity = toInteger(r.severity),
    rel.isPrimary = (r.isPrimary = 'true'),
    rel.since = date(r.since)
"""

Q_REVIEWED = """
UNWIND $rows AS r
MATCH (u:User {username: r.username})
MATCH (p:Product {productId: toInteger(r.productId)})
MERGE (u)-[rel:REVIEWED]->(p)
SET rel.rating = toFloat(r.rating),
    rel.comment = CASE r.comment WHEN '' THEN null ELSE r.comment END,
    rel.reviewDate = date(r.reviewDate),
    rel.wouldRecommend = (r.wouldRecommend = 'true')
"""

Q_FAVORITED = """
UNWIND $rows AS r
MATCH (u:User {username: r.username})
MATCH (p:Product {productId: toInteger(r.productId)})
MERGE (u)-[rel:FAVORITED]->(p)
SET rel.addedAt = date(r.addedAt),
    rel.notes = CASE r.notes WHEN '' THEN null ELSE r.notes END,
    rel.isPurchased = (r.isPurchased = 'true')
"""

Q_HAS_ROUTINE = """
UNWIND $rows AS r
MATCH (u:User {username: r.username})
MATCH (rt:Routine {routineId: toInteger(r.routineId)})
MERGE (u)-[rel:HAS_ROUTINE]->(rt)
SET rel.startedAt = date(r.startedAt),
    rel.isActive = (r.isActive = 'true'),
    rel.frequency = r.frequency
"""

Q_INCLUDES = """
UNWIND $rows AS r
MATCH (rt:Routine {routineId: toInteger(r.routineId)})
MATCH (p:Product {productId: toInteger(r.productId)})
MERGE (rt)-[rel:INCLUDES]->(p)
SET rel.step = toInteger(r.step),
    rel.notes = CASE r.notes WHEN '' THEN null ELSE r.notes END,
    rel.mandatory = (r.mandatory = 'true')
"""

Q_SIMILAR_TO = """
MATCH (a:Product)-[:CONTAINS]->(i:Ingredient)<-[:CONTAINS]-(b:Product)
WHERE a.productId < b.productId
WITH a, b, COUNT(i) AS sharedIngredients
WHERE sharedIngredients >= 5
WITH a, b, sharedIngredients,
     round(toFloat(sharedIngredients) / 10.0, 2) AS simScore
WHERE simScore <= 1.0
MERGE (a)-[rel:SIMILAR_TO]->(b)
SET rel.similarityScore = simScore,
    rel.sharedIngredients = sharedIngredients,
    rel.reason = 'ingredientes activos compartidos'
"""



def main():
    uri, usuario, contrasena = load_credentials()
    print(f"\nConectando a {uri} ...")
    driver = GraphDatabase.driver(uri, auth=(usuario, contrasena))
    driver.verify_connectivity()
    print("Conectado.\n")

    with driver.session() as session:

        print("Creando restricciones ...")
        for constraint in CONSTRAINTS:
            session.run(constraint)
        print("  Hecho.\n")

        print("Cargando nodos ...")
        batch_run(session, Q_SKINTYPES, read_csv("skintypes.csv"), label="SkinType")
        batch_run(session, Q_SKINCONCERNS, read_csv("skinconcerns.csv"), label="SkinConcern")
        batch_run(session, Q_CATEGORIES, read_csv("categories.csv"), label="Category")
        batch_run(session, Q_BRANDS, read_csv("brands.csv"), label="Brand")
        batch_run(session, Q_INGREDIENTS, read_csv("ingredients.csv"), label="Ingredient")
        batch_run(session, Q_PRODUCTS, read_csv("products.csv"), batch_size=200, label="Product")
        batch_run(session, Q_USERS, read_csv("users.csv"), label="User / User:Admin")
        batch_run(session, Q_ROUTINES, read_csv("routines.csv"), label="Routine")

        print("\nCargando relaciones ...")
        batch_run(session, Q_BELONGS_TO, read_csv("rel_product_brand.csv"), batch_size=500, label="BELONGS_TO")
        batch_run(session, Q_HAS_CATEGORY, read_csv("rel_product_category.csv"), batch_size=500, label="HAS_CATEGORY")
        batch_run(session, Q_CONTAINS, read_csv("rel_product_ingredient.csv"), batch_size=500, label="CONTAINS")
        batch_run(session, Q_SUITABLE_FOR, read_csv("rel_product_skintype.csv"), batch_size=500, label="SUITABLE_FOR")
        batch_run(session, Q_TARGETS, read_csv("rel_product_skinconcern.csv"), batch_size=500, label="TARGETS")
        batch_run(session, Q_HAS_SKIN_TYPE, read_csv("rel_user_skintype.csv"), label="HAS_SKIN_TYPE")
        batch_run(session, Q_HAS_CONCERN, read_csv("rel_user_concern.csv"), label="HAS_CONCERN")
        batch_run(session, Q_REVIEWED, read_csv("rel_user_product_reviewed.csv"), label="REVIEWED")
        batch_run(session, Q_FAVORITED, read_csv("rel_user_product_favorited.csv"), label="FAVORITED")
        batch_run(session, Q_HAS_ROUTINE, read_csv("rel_user_routine.csv"), label="HAS_ROUTINE")
        batch_run(session, Q_INCLUDES, read_csv("rel_routine_product.csv"), label="INCLUDES")

        print("\nCalculando relaciones SIMILAR_TO ...")
        run(session, Q_SIMILAR_TO, label="SIMILAR_TO (ingredientes compartidos >= 3)")

        print("\nConteo final de nodos:")
        for etiqueta in ["Product","Brand","Ingredient","Category","SkinType","SkinConcern","User","Routine"]:
            conteo = session.run(f"MATCH (n:{etiqueta}) RETURN count(n) AS c").single()["c"]
            print(f"  {etiqueta:20s}: {conteo:>5}")

        print("\nConteo final de relaciones:")
        for relacion in ["BELONGS_TO","HAS_CATEGORY","CONTAINS","SUITABLE_FOR","TARGETS",
                         "SIMILAR_TO","HAS_SKIN_TYPE","HAS_CONCERN","REVIEWED","FAVORITED",
                         "HAS_ROUTINE","INCLUDES"]:
            conteo = session.run(f"MATCH ()-[r:{relacion}]->() RETURN count(r) AS c").single()["c"]
            print(f"  {relacion:20s}: {conteo:>6}")

    driver.close()
    print("\nTerminado.")

main()
