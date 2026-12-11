// name: recommend_repair
// description: Business rule "cheapest fix that works": among solutions applied at least 5 times on comparable units for this fault, the cheapest one that holds in at least 70% of the cases, then the alternatives in order. Returns nothing when the evidence is too thin to recommend.
// params: equipmentId (string), faultCode (string)
MATCH (m0:Unit {equipmentId: $equipmentId})-[:COMPARABLE_TO]->(m:Unit)
MATCH (t:ServiceTicket)-[:CONCERNS_UNIT]->(m)
MATCH (t)-[:CITES_FAULT_CODE]->(:FaultCode {faultCode: $faultCode})
MATCH (t)-[:APPLIED_SOLUTION]->(s:RepairSolution)
WITH s, count(DISTINCT t) AS repairs, count(DISTINCT CASE WHEN t:IneffectiveRepair THEN t END) AS ineffective
WITH s, repairs, toInteger(round(100.0 * (repairs - ineffective) / repairs)) AS successPct
WHERE repairs >= 5 AND successPct >= 70
RETURN s.solutionCode AS solution, s.solutionName AS solutionName, s.indicativeCostEur AS costEur,
       s.firmwareVersion AS firmwareVersion, repairs, successPct
ORDER BY costEur ASC, successPct DESC
