// 10_fsm_ticket_header + 10b window + 12_ai_ticket_text_extraction -> ServiceTicket
UNWIND $rows AS row
MATCH (u:Unit {unitCode: row.unit_code})
MATCH (c:Configuration {configCode: row.config_code})
MATCH (s:RepairSolution {solutionCode: row.solution_code})
CREATE (t:ServiceTicket)
SET t += row.props
CREATE (t)-[:CONCERNS_UNIT]->(u)
CREATE (t)-[:CLASSIFIED_AS]->(c)
CREATE (t)-[:APPLIED_SOLUTION]->(s);
UNWIND $rows AS row
WITH row WHERE row.fault_code IS NOT NULL
MATCH (t:ServiceTicket {ticketNumber: row.ticket_number})
MATCH (f:FaultCode {faultCode: row.fault_code})
CREATE (t)-[:CITES_FAULT_CODE {source: 'AI text extraction'}]->(f)
