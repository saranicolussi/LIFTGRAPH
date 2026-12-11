// Lookup indexes used by the loader and by the rules. Each statement is run on its own;
// if a statement is not supported by the installed Relate version the build continues without it.
CREATE INDEX unit_code IF NOT EXISTS FOR (n:Unit) ON (n.unitCode);
CREATE INDEX unit_equipment IF NOT EXISTS FOR (n:Unit) ON (n.equipmentId);
CREATE INDEX unit_tag IF NOT EXISTS FOR (n:Unit) ON (n.unitTag);
CREATE INDEX config_code IF NOT EXISTS FOR (n:Configuration) ON (n.configCode);
CREATE INDEX fault_code IF NOT EXISTS FOR (n:FaultCode) ON (n.faultCode);
CREATE INDEX fault_tool_code IF NOT EXISTS FOR (n:FaultCode) ON (n.serviceToolCode);
CREATE INDEX component_code IF NOT EXISTS FOR (n:Component) ON (n.componentCode);
CREATE INDEX part_number IF NOT EXISTS FOR (n:Part) ON (n.partNumber);
CREATE INDEX part_refurb IF NOT EXISTS FOR (n:Part) ON (n.refurbishedPartNumber);
CREATE INDEX solution_code IF NOT EXISTS FOR (n:RepairSolution) ON (n.solutionCode);
CREATE INDEX ticket_number IF NOT EXISTS FOR (n:ServiceTicket) ON (n.ticketNumber);
CREATE INDEX session_id IF NOT EXISTS FOR (n:ServiceSession) ON (n.sessionId);
CREATE INDEX event_equipment IF NOT EXISTS FOR (n:MonitoringEvent) ON (n.reportedEquipmentId);
CREATE INDEX oem_code IF NOT EXISTS FOR (n:OemErrorCode) ON (n.oemErrorCode);
CREATE INDEX procedure_id IF NOT EXISTS FOR (n:GuidedProcedure) ON (n.procedureId);
