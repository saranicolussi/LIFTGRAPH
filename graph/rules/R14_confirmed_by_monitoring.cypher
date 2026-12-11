// R14 · IF the unit had sent the same fault code through remote monitoring in the 30 days before the
// failure THEN the ticket is a MonitoringConfirmedTicket.
MATCH (t:ServiceTicket)-[:CONCERNS_UNIT]->(u:Unit)
MATCH (t)-[:CITES_FAULT_CODE]->(f:FaultCode)
MATCH (e:MonitoringEvent)-[:OBSERVED_ON]->(u)
MATCH (e)-[:REPORTS_FAULT_CODE]->(f)
WHERE e.eventDate >= t.monitoringCheckFromDate AND e.eventDate <= t.failureDate
SET t:MonitoringConfirmedTicket
