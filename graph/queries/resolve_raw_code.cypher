// name: resolve_raw_code
// description: Translate a raw code as shown by the service tool or written in a ticket (standard 2104.7 / 2104-7 format, or a proprietary controller code like 6231) into the standard fault code, using the controller platform of the given elevator.
// params: unitId (equipment id, unit tag or unit code), rawCode (string)
MATCH (u:Unit) WHERE u.equipmentId = $unitId OR u.unitTag = $unitId OR u.unitCode = $unitId
MATCH (u)-[:HAS_CONTROLLER_PLATFORM]->(p:ControllerPlatform)<-[:DEFINED_FOR_PLATFORM]-(o:OemErrorCode)-[:MEANS_FAULT_CODE]->(f:FaultCode)
WHERE o.oemErrorCode = $rawCode
RETURN 'proprietary code on ' + p.platformCode AS format, f.faultCode AS faultCode, f.faultDescription AS description,
       f.moduleName AS module, f.severity AS severity
UNION ALL
MATCH (f:FaultCode) WHERE f.serviceToolCode = $rawCode OR f.faultCode = $rawCode
RETURN 'standard LMS code' AS format, f.faultCode AS faultCode, f.faultDescription AS description,
       f.moduleName AS module, f.severity AS severity
