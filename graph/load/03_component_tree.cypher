// 03_ref_component_tree -> Component (system / subsystem / assembly)
UNWIND $rows AS row
MERGE (c:Component {componentCode: row.component_code})
SET c.componentName = row.component_name, c.componentLevel = row.component_level;
UNWIND $rows AS row
WITH row WHERE row.parent_component_code IS NOT NULL
MATCH (c:Component {componentCode: row.component_code})
MATCH (p:Component {componentCode: row.parent_component_code})
MERGE (c)-[:PART_OF]->(p)
