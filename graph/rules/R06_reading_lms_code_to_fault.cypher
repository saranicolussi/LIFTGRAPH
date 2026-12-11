// R06 · Same fault across formats: IF the raw code read by the service tool equals the service-tool
// format of a standard fault code (e.g. 2104.7) THEN the reading refers to that fault code.
MATCH (r:ServiceReading)
MATCH (f:FaultCode) WHERE f.serviceToolCode = r.rawFaultCode
MERGE (r)-[:READS_FAULT_CODE {rule: 'R06'}]->(f)
