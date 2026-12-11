// R08 · IF the ticket text cites only a proprietary code THEN the ticket cites the equivalent standard
// fault code for the controller platform of its configuration.
MATCH (t:ServiceTicket)-[:CLASSIFIED_AS]->(:Configuration)-[:HAS_CONTROLLER_PLATFORM]->(p:ControllerPlatform)
WHERE t.citedOemErrorCode IS NOT NULL
MATCH (o:OemErrorCode)-[:DEFINED_FOR_PLATFORM]->(p)
WHERE o.oemErrorCode = t.citedOemErrorCode
MATCH (o)-[:MEANS_FAULT_CODE]->(f:FaultCode)
MERGE (t)-[:CITES_FAULT_CODE {rule: 'R08'}]->(f)
