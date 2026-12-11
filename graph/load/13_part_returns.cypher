// 13_qlt_part_return_analysis -> PartReturnAnalysis
UNWIND $rows AS row
MATCH (t:ServiceTicket {ticketNumber: row.ticket_number})
CREATE (r:PartReturnAnalysis)
SET r += row.props
CREATE (r)-[:FOR_TICKET]->(t)
