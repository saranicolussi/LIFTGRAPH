// R09a · IF the part number on a ticket line equals a catalogue part number THEN the line refers to that part.
MATCH (l:TicketLine) WHERE l.recordedPartNumber IS NOT NULL
MATCH (p:Part) WHERE p.partNumber = l.recordedPartNumber
MERGE (l)-[:REFERS_TO_PART {rule: 'R09a'}]->(p)
