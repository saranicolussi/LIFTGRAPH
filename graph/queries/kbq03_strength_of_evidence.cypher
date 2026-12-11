// name: kbq03_strength_of_evidence
// description: KBQ-03. How strong is the evidence for this fault on comparable units: tickets, distinct units, tickets confirmed by remote monitoring before the failure, returned parts analysed, parts found without defect, first and last case, and an evidence level (STRONG >= 15 tickets on >= 8 units, MODERATE >= 8 tickets, otherwise INSUFFICIENT).
// params: equipmentId (string), faultCode (string)
MATCH (m0:Unit {equipmentId: $equipmentId})-[:COMPARABLE_TO]->(m:Unit)
MATCH (t:ServiceTicket)-[:CONCERNS_UNIT]->(m)
MATCH (t)-[:CITES_FAULT_CODE]->(:FaultCode {faultCode: $faultCode})
OPTIONAL MATCH (r:PartReturnAnalysis)-[:FOR_TICKET]->(t)
WITH count(DISTINCT t) AS repairs, count(DISTINCT m) AS units,
     count(DISTINCT CASE WHEN t:MonitoringConfirmedTicket THEN t END) AS confirmedByMonitoring,
     count(DISTINCT r) AS partsAnalysed,
     count(DISTINCT CASE WHEN t:UnnecessaryReplacement THEN t END) AS partNoFaultFound,
     min(t.failureDate) AS firstCase, max(t.failureDate) AS lastCase
RETURN repairs, units, confirmedByMonitoring, partsAnalysed, partNoFaultFound, firstCase, lastCase,
       CASE WHEN repairs >= 15 AND units >= 8 THEN 'STRONG'
            WHEN repairs >= 8 THEN 'MODERATE'
            ELSE 'INSUFFICIENT' END AS evidenceLevel
