// R13 · IF the returned part was found without defect by the repair centre
// THEN the replacement was an UnnecessaryReplacement.
MATCH (r:PartReturnAnalysis)-[:FOR_TICKET]->(t:ServiceTicket)
WHERE r.verdict = 'NO_FAULT_FOUND'
SET t:UnnecessaryReplacement
