// R16 · IF a component sits one or two levels below a SYSTEM node THEN it belongs to that system.
MATCH (c:Component)-[:PART_OF*1..2]->(s:Component)
WHERE s.componentLevel = 'SYSTEM'
MERGE (c)-[:IN_SYSTEM {rule: 'R16'}]->(s)
