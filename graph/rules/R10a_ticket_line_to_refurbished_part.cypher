// R10a · IF the part number on a line is the refurbished number of a catalogue part (base number + R)
// THEN the line refers to the base part and is marked as refurbished.
MATCH (l:TicketLine) WHERE l.recordedPartNumber IS NOT NULL
MATCH (p:Part) WHERE p.refurbishedPartNumber = l.recordedPartNumber
MERGE (l)-[:REFERS_TO_PART {rule: 'R10a'}]->(p)
SET l.isRefurbished = true
