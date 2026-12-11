// name: parts_replaced_together
// description: Which other parts are usually fitted on the same ticket as a given part (consequential parts to bring to the job). The part can be given by number or by part of its description.
// params: part (string)
MATCH (p:Part) WHERE p.partNumber = $part OR toLower(p.partDescription) CONTAINS toLower($part)
MATCH (p)<-[:REFERS_TO_PART]-(:TicketLine)-[:PART_OF_TICKET]->(t:ServiceTicket)
WITH p, collect(DISTINCT t) AS tickets
UNWIND tickets AS t
MATCH (t)<-[:PART_OF_TICKET]-(:TicketLine)-[:REFERS_TO_PART]->(q:Part)
WHERE q <> p
RETURN p.partDescription AS part, q.partNumber AS partNumber, q.partDescription AS fittedWith,
       count(DISTINCT t) AS together, size(tickets) AS ticketsWithPart
ORDER BY together DESC
