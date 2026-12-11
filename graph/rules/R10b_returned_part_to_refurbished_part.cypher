// R10b · IF a returned part number is a refurbished number THEN the analysis refers to the base part.
MATCH (r:PartReturnAnalysis)
MATCH (p:Part) WHERE p.refurbishedPartNumber = r.recordedPartNumber
MERGE (r)-[:REFERS_TO_PART {rule: 'R10b'}]->(p)
