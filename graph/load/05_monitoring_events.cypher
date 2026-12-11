// 05_mon_fault_days -> MonitoringEvent (one unit, one code, one day). The unit is linked later by rule R01.
UNWIND $rows AS row
MATCH (f:FaultCode {faultCode: row.fault_code})
CREATE (e:MonitoringEvent)
SET e += row.props
CREATE (e)-[:REPORTS_FAULT_CODE]->(f)
