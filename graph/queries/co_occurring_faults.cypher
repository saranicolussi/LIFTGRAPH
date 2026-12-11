// name: co_occurring_faults
// description: For a fault code, which other fault codes the same elevators reported through remote monitoring in the 30 days before the failure (early warning signals).
// params: faultCode (string), limit (integer)
MATCH (t:ServiceTicket)-[:CITES_FAULT_CODE]->(f:FaultCode {faultCode: $faultCode})
WITH f, collect(t) AS tickets
UNWIND tickets AS t
MATCH (t)-[:CONCERNS_UNIT]->(u:Unit)<-[:OBSERVED_ON]-(e:MonitoringEvent)-[:REPORTS_FAULT_CODE]->(g:FaultCode)
WHERE g <> f AND e.eventDate >= t.monitoringCheckFromDate AND e.eventDate <= t.failureDate
RETURN g.faultCode AS faultCode, g.faultDescription AS description, count(DISTINCT t) AS tickets, size(tickets) AS totalTickets
ORDER BY tickets DESC
LIMIT $limit
