// 06_ref_oem_code_crossref -> OemErrorCode (proprietary code, valid on one controller platform only)
UNWIND $rows AS row
MATCH (p:ControllerPlatform {platformCode: row.controller_platform})
MATCH (f:FaultCode {faultCode: row.fault_code})
CREATE (o:OemErrorCode)
SET o += row.props
CREATE (o)-[:DEFINED_FOR_PLATFORM]->(p)
CREATE (o)-[:MEANS_FAULT_CODE]->(f)
