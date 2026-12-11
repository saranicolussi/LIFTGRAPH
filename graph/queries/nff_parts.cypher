// name: nff_parts
// description: Parts most often replaced and then found without defect by the repair centre (avoidable cost), with the fault code they were replaced for.
// params: limit (integer)
MATCH (r:PartReturnAnalysis)-[:FOR_TICKET]->(t:ServiceTicket)-[:CITES_FAULT_CODE]->(f:FaultCode)
WHERE r.verdict = 'NO_FAULT_FOUND'
MATCH (r)-[:REFERS_TO_PART]->(p:Part)
RETURN p.partNumber AS partNumber, p.partDescription AS part, f.faultCode AS faultCode, count(DISTINCT r) AS noFaultFound
ORDER BY noFaultFound DESC
LIMIT $limit
