// 07_svc_tool_fault_readings -> ServiceSession, ServiceReading. The unit is linked later by rule R02,
// the fault code by rules R06 (LMS format) and R07 (proprietary code).
UNWIND $rows AS row
MERGE (s:ServiceSession {sessionId: row.session_id})
SET s += row.session
CREATE (r:ServiceReading)
SET r += row.props
CREATE (r)-[:IN_SESSION]->(s)
