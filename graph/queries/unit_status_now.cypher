// name: unit_status_now
// description: What is happening now on an elevator: remote-monitoring fault days and service-tool readings (with module firmware version) since a date. The two sources identify the unit differently (equipment id vs unit tag); the graph joins them.
// params: equipmentId (string), since (ISO date string, e.g. 2026-11-01)
MATCH (u:Unit {equipmentId: $equipmentId})<-[:OBSERVED_ON]-(e:MonitoringEvent)-[:REPORTS_FAULT_CODE]->(f:FaultCode)
WHERE e.eventDate >= $since
RETURN 'remote monitoring' AS source, e.eventDate AS at, f.faultCode AS faultCode, f.faultDescription AS description,
       toString(e.occurrences) + ' occurrences' AS detail
UNION ALL
MATCH (u:Unit {equipmentId: $equipmentId})<-[:PERFORMED_ON]-(s:ServiceSession)<-[:IN_SESSION]-(r:ServiceReading)-[:READS_FAULT_CODE]->(f:FaultCode)
WHERE s.sessionTimestamp >= $since
RETURN 'service tool' AS source, s.sessionTimestamp AS at, f.faultCode AS faultCode, f.faultDescription AS description,
       r.controllerModule + ' firmware ' + r.moduleSwVersion + ', raw code ' + r.rawFaultCode + ', ' + r.faultStatus AS detail
