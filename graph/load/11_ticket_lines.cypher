// 11_fsm_ticket_position -> TicketLine, plus failed component and causal part on the ticket.
// Part numbers on lines are linked to the catalogue later by rules R09a / R10a.
UNWIND $rows AS row
MATCH (t:ServiceTicket {ticketNumber: row.ticket_number})
CREATE (l:TicketLine)
SET l += row.props
CREATE (l)-[:PART_OF_TICKET]->(t);
UNWIND $rows AS row
WITH row WHERE row.position_number = 10
MATCH (t:ServiceTicket {ticketNumber: row.ticket_number})
MATCH (c:Component {componentCode: row.component_defect_code})
MATCH (p:Part {partNumber: row.causal_part_number})
SET t.failureCode = row.failure_code
MERGE (t)-[:FAILED_COMPONENT]->(c)
MERGE (t)-[:CAUSAL_PART]->(p)
