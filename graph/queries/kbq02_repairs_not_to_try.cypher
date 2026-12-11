// name: kbq02_repairs_not_to_try
// description: KBQ-02. Repair solutions that failed in more than half of the cases for this fault on comparable units, with how many replaced parts were found without defect. These should not be tried first.
// params: equipmentId (string), faultCode (string)
MATCH (m0:Unit {equipmentId: $equipmentId})-[:COMPARABLE_TO]->(m:Unit)
MATCH (t:ServiceTicket)-[:CONCERNS_UNIT]->(m)
MATCH (t)-[:CITES_FAULT_CODE]->(:FaultCode {faultCode: $faultCode})
MATCH (t)-[:APPLIED_SOLUTION]->(s:RepairSolution)
WITH s,
     count(DISTINCT t) AS repairs,
     count(DISTINCT CASE WHEN t:IneffectiveRepair THEN t END) AS ineffective,
     count(DISTINCT CASE WHEN t:UnnecessaryReplacement THEN t END) AS partNoFaultFound
WHERE ineffective * 2 > repairs
RETURN s.solutionCode AS solution, s.solutionName AS solutionName, repairs, ineffective, partNoFaultFound,
       toInteger(round(100.0 * ineffective / repairs)) AS failurePct
ORDER BY failurePct DESC
