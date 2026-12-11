// R05 · IF two different units have the same configuration THEN they are comparable.
MATCH (a:Unit)-[:HAS_CONFIGURATION]->(c:Configuration)<-[:HAS_CONFIGURATION]-(b:Unit)
WHERE a <> b
MERGE (a)-[:COMPARABLE_TO {rule: 'R05'}]->(b)
