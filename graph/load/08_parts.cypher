// 08_prt_part_master + 08b_prt_refurbished_part_numbers -> Part
UNWIND $rows AS row
MERGE (p:Part {partNumber: row.part_number})
SET p += row.props
WITH p, row
MATCH (c:Component {componentCode: row.component_code})
MERGE (p)-[:IN_COMPONENT]->(c)
