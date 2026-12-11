// R01 · Same unit across systems: IF the equipment id sent by remote monitoring equals the equipment id
// of a unit THEN the event was observed on that unit.
MATCH (e:MonitoringEvent)
MATCH (u:Unit) WHERE u.equipmentId = e.reportedEquipmentId
MERGE (e)-[:OBSERVED_ON {rule: 'R01'}]->(u)
