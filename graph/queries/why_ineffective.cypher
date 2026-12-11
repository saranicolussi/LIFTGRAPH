// name: why_ineffective
// description: Explain why a ticket is classified as an ineffective repair: the monitoring events that show the fault coming back (rule R11) and the later tickets that repeat it (rule R12).
// params: ticketNumber (string)
MATCH (t:ServiceTicket {ticketNumber: $ticketNumber})-[r:FOLLOWED_BY_RECURRENCE]->(e:MonitoringEvent)
RETURN 'R11 recurrence in remote monitoring' AS evidence, e.eventDate AS at, e.recordId AS reference, t.repairDate AS repairDate
UNION ALL
MATCH (t:ServiceTicket {ticketNumber: $ticketNumber})-[:FOLLOWED_BY_REPEAT_TICKET]->(b:ServiceTicket)
RETURN 'R12 repeat ticket' AS evidence, b.failureDate AS at, b.ticketNumber AS reference, t.repairDate AS repairDate
