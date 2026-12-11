// 09_ref_repair_solution_catalog -> RepairSolution
UNWIND $rows AS row
MERGE (s:RepairSolution {solutionCode: row.solution_code})
SET s += row.props
WITH s, row
MATCH (c:Component {componentCode: row.component_code})
MERGE (s)-[:TARGETS_COMPONENT]->(c)
WITH s, row WHERE row.main_part_number IS NOT NULL
MATCH (p:Part {partNumber: row.main_part_number})
MERGE (s)-[:MAIN_PART]->(p)
