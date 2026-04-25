"""
Beauty Hub — PageRank sobre subgrafo REVIEWED + FAVORITED
CC3089 Base de Datos 2, Proyecto No. 2
"""
import os
from pathlib import Path
from dotenv import load_dotenv
import networkx as nx
from neo4j import GraphDatabase

BASE = Path(__file__).parent
load_dotenv(BASE / ".env")

def load_credentials():
    uri = os.getenv("NEO4J_URI")
    username = os.getenv("NEO4J_USERNAME")
    password = os.getenv("NEO4J_PASSWORD")
    if not all([uri, username, password]):
        raise ValueError("Missing NEO4J_URI, NEO4J_USERNAME or NEO4J_PASSWORD in .env")
    return uri, username, password


def main():
    uri, username, password = load_credentials()
    print(f"\nConectando a {uri} ...")
    driver = GraphDatabase.driver(uri, auth=(username, password))
    driver.verify_connectivity()
    print("Conectado.\n")

    with driver.session() as session:

        print("Leyendo relaciones REVIEWED y FAVORITED ...")
        rows = session.run("""
            MATCH (u:User)-[r:REVIEWED|FAVORITED]->(p:Product)
            RETURN u.username AS src, p.productId AS dst, type(r) AS rel
        """).data()
        print(f"  {len(rows)} edges cargados")

        print("Construyendo grafo dirigido ...")
        G = nx.DiGraph()
        for row in rows:
            weight = 1.5 if row["rel"] == "FAVORITED" else 1.0
            G.add_edge(row["src"], row["dst"], weight=weight)
        print(f"  {G.number_of_nodes()} nodos, {G.number_of_edges()} edges")

        print("Calculando PageRank ...")
        scores = nx.pagerank(G, alpha=0.85, max_iter=20, weight="weight")

        product_scores = [
            {"productId": node, "score": round(score, 6)}
            for node, score in scores.items()
            if isinstance(node, int)
        ]
        print(f"  {len(product_scores)} productos con score")

        print("Escribiendo pageRankScore en Neo4j ...")
        result = session.run("""
            UNWIND $rows AS r
            MATCH (p:Product {productId: r.productId})
            SET p.pageRankScore = r.score
        """, {"rows": product_scores})
        summary = result.consume().counters
        print(f"  props actualizados: {summary.properties_set}")

    driver.close()
    print("\nTerminado.")


main()
