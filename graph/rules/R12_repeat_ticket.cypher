// R12 · Did the repair work? IF a new ticket on the same unit for the same fault code has its failure
// within 90 days of the previous repair THEN the new ticket repeats the previous one, and the previous
// repair is an IneffectiveRepair.
MATCH (a:ServiceTicket)-[:CONCERNS_UNIT]->(u:Unit)<-[:CONCERNS_UNIT]-(b:ServiceTicket)
WHERE a <> b AND b.failureDate > a.repairDate AND b.failureDate <= a.followUpEndDate
MATCH (a)-[:CITES_FAULT_CODE]->(f:FaultCode)<-[:CITES_FAULT_CODE]-(b)
MERGE (b)-[:REPEAT_OF {rule: 'R12'}]->(a)
MERGE (a)-[:FOLLOWED_BY_REPEAT_TICKET {rule: 'R12'}]->(b)
SET a:IneffectiveRepair
