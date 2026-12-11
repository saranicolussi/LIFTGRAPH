// 14_svc_guided_procedure_steps -> GuidedProcedure, ProcedureStep
UNWIND $rows AS row
MATCH (f:FaultCode {faultCode: row.fault_code})
MERGE (g:GuidedProcedure {procedureId: row.procedure_id})
SET g.procedureTitle = row.procedure_title, g.platformScope = row.controller_platform_scope
MERGE (g)-[:FOR_FAULT_CODE]->(f)
CREATE (s:ProcedureStep)
SET s += row.props
CREATE (s)-[:STEP_OF]->(g)
