// 02_prd_unit_registry -> Unit (the installed elevator, with its three identifiers)
UNWIND $rows AS row
MERGE (u:Unit {unitCode: row.unit_code})
SET u += row.props
WITH u, row
MATCH (c:Configuration {configCode: row.config_code})
MERGE (u)-[:HAS_CONFIGURATION]->(c)
