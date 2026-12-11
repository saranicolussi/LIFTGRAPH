// R04 · IF a unit has a configuration AND the configuration has a controller platform
// THEN the unit has that controller platform.
MATCH (u:Unit)-[:HAS_CONFIGURATION]->(:Configuration)-[:HAS_CONTROLLER_PLATFORM]->(p:ControllerPlatform)
MERGE (u)-[:HAS_CONTROLLER_PLATFORM {rule: 'R04'}]->(p)
