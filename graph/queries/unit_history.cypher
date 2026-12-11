// name: unit_history
// description: Service history of one elevator in date order: every ticket with fault code, applied solution, whether the repair held, whether the replaced part was found without defect, and cost.
// params: unitId (equipment id, unit tag or unit code)
MATCH (u:Unit) WHERE u.equipmentId = $unitId OR u.unitTag = $unitId OR u.unitCode = $unitId
MATCH (t:ServiceTicket)-[:CONCERNS_UNIT]->(u)
MATCH (t)-[:APPLIED_SOLUTION]->(s:RepairSolution)
OPTIONAL MATCH (t)-[:CITES_FAULT_CODE]->(f:FaultCode)
RETURN t.ticketNumber AS ticket, t.failureDate AS failureDate, t.repairDate AS repairDate, f.faultCode AS faultCode,
       s.solutionCode AS solution, s.solutionName AS solutionName,
       CASE WHEN t:IneffectiveRepair THEN 'did not hold' ELSE 'held' END AS outcome,
       t:UnnecessaryReplacement AS partNoFaultFound, t.totalAmountEur AS amountEur
ORDER BY failureDate
