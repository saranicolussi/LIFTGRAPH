// 04_ref_fault_code_dictionary + 04b_ref_fault_code_service_tool_format -> FaultCode
UNWIND $rows AS row
MERGE (f:FaultCode {faultCode: row.fault_code})
SET f += row.props
WITH f, row
MATCH (c:Component {componentCode: row.component_code})
MERGE (f)-[:AFFECTS_COMPONENT]->(c)
