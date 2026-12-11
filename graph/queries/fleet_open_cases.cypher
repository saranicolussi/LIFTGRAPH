// name: fleet_open_cases
// description: Fleet triage. Elevators that reported an out-of-service or degraded fault (alarm class A or B) through remote monitoring since a date and have no service ticket since that date, ranked by the number of fault days.
// params: since (ISO date string), limit (integer)
MATCH (e:MonitoringEvent)-[:OBSERVED_ON]->(u:Unit)
MATCH (e)-[:REPORTS_FAULT_CODE]->(f:FaultCode)
WHERE e.eventDate >= $since AND f.alarmClass IN ['A', 'B']
WITH u, f, count(e) AS faultDays, max(e.eventDate) AS lastSeen
WHERE NOT EXISTS { (t:ServiceTicket)-[:CONCERNS_UNIT]->(u) WHERE t.failureDate >= $since }
MATCH (u)-[:HAS_CONFIGURATION]->(c:Configuration)
RETURN u.equipmentId AS equipmentId, u.unitTag AS unitTag, c.modelName AS model, u.buildingType AS building,
       f.faultCode AS faultCode, f.faultDescription AS description, f.alarmClass AS alarmClass, faultDays, lastSeen
ORDER BY faultDays DESC, lastSeen DESC
LIMIT $limit
