// R07 · Same fault across formats: IF the raw code is a proprietary code defined for the controller
// platform of the unit THEN the reading refers to the equivalent standard fault code (e.g. 6231 on C60 -> 4201-0).
MATCH (r:ServiceReading)-[:IN_SESSION]->(:ServiceSession)-[:PERFORMED_ON]->(:Unit)-[:HAS_CONTROLLER_PLATFORM]->(p:ControllerPlatform)
MATCH (o:OemErrorCode)-[:DEFINED_FOR_PLATFORM]->(p)
WHERE o.oemErrorCode = r.rawFaultCode
MATCH (o)-[:MEANS_FAULT_CODE]->(f:FaultCode)
MERGE (r)-[:READS_FAULT_CODE {rule: 'R07'}]->(f)
