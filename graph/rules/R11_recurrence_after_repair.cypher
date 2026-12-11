// R11 · Did the repair work? IF, after the repair and up to the end of the 90-day follow-up window,
// the same unit sends the same fault code again through remote monitoring
// THEN the repair was followed by a recurrence and is an IneffectiveRepair (a callback).
MATCH (t:ServiceTicket)-[:CONCERNS_UNIT]->(u:Unit)
MATCH (t)-[:CITES_FAULT_CODE]->(f:FaultCode)
MATCH (e:MonitoringEvent)-[:OBSERVED_ON]->(u)
MATCH (e)-[:REPORTS_FAULT_CODE]->(f)
WHERE e.eventDate > t.repairDate AND e.eventDate <= t.followUpEndDate
MERGE (t)-[:FOLLOWED_BY_RECURRENCE {rule: 'R11'}]->(e)
SET t:IneffectiveRepair
