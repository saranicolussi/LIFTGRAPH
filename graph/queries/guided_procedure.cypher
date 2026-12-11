// name: guided_procedure
// description: The guided diagnostic procedure for a fault code, step by step, with special tools and estimated minutes.
// params: faultCode (string)
MATCH (g:GuidedProcedure)-[:FOR_FAULT_CODE]->(:FaultCode {faultCode: $faultCode})
MATCH (s:ProcedureStep)-[:STEP_OF]->(g)
RETURN g.procedureTitle AS procedure, g.platformScope AS platformScope, s.stepNumber AS step,
       s.instruction AS instruction, s.specialTool AS tool, s.estimatedMinutes AS minutes
ORDER BY step
