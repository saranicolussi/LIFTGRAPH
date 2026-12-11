// name: kbq01_how_fixed_on_comparable_units
// description: KBQ-01. For a fault on an elevator, which repair solutions were applied on comparable units (same configuration), how many repairs did not hold (callback within 90 days) and what is each solution's success rate and indicative cost. Sorted best first, cheapest first on ties.
// params: equipmentId (string, e.g. ELVU0630GLBS77703), faultCode (string, standard LMS code e.g. 2104-7)
MATCH (m0:Unit {equipmentId: $equipmentId})-[:COMPARABLE_TO]->(m:Unit)
MATCH (t:ServiceTicket)-[:CONCERNS_UNIT]->(m)
MATCH (t)-[:CITES_FAULT_CODE]->(:FaultCode {faultCode: $faultCode})
MATCH (t)-[:APPLIED_SOLUTION]->(s:RepairSolution)
WITH s,
     count(DISTINCT t) AS repairs,
     count(DISTINCT CASE WHEN t:IneffectiveRepair THEN t END) AS ineffective,
     count(DISTINCT CASE WHEN t:UnnecessaryReplacement THEN t END) AS partNoFaultFound
RETURN s.solutionCode AS solution, s.solutionName AS solutionName, s.indicativeCostEur AS costEur,
       repairs, repairs - ineffective AS effective, ineffective, partNoFaultFound,
       toInteger(round(100.0 * (repairs - ineffective) / repairs)) AS successPct
ORDER BY successPct DESC, costEur ASC
