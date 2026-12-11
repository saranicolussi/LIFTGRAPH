// R02 · Same unit across systems: IF the unit tag typed by the technician equals the tag of a unit
// THEN the service-tool session was performed on that unit.
MATCH (s:ServiceSession)
MATCH (u:Unit) WHERE u.unitTag = s.enteredUnitTag
MERGE (s)-[:PERFORMED_ON {rule: 'R02'}]->(u)
