// R09b · IF the part number of a returned part equals a catalogue part number THEN the analysis refers to that part.
MATCH (r:PartReturnAnalysis)
MATCH (p:Part) WHERE p.partNumber = r.recordedPartNumber
MERGE (r)-[:REFERS_TO_PART {rule: 'R09b'}]->(p)
