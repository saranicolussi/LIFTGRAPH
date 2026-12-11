// name: graph_overview
// description: Node counts per label, including the labels inferred by the rules (IneffectiveRepair, UnnecessaryReplacement, MonitoringConfirmedTicket). Useful as a first orientation.
// params: none
MATCH (n)
UNWIND labels(n) AS label
RETURN label, count(*) AS nodes
ORDER BY nodes DESC
