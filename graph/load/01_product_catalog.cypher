// 01_prd_product_catalog -> Brand, Series, ControllerPlatform, Configuration
UNWIND $rows AS row
MERGE (b:Brand {brandCode: row.brand_code})
SET b.brandName = row.brand_name
MERGE (s:Series {seriesCode: row.series_code})
SET s.seriesName = row.series_name
MERGE (s)-[:OF_BRAND]->(b)
MERGE (p:ControllerPlatform {platformCode: row.controller_platform})
SET p.platformDescription = row.controller_platform_description
MERGE (c:Configuration {configCode: row.config_code})
SET c += row.props
MERGE (c)-[:IN_SERIES]->(s)
MERGE (c)-[:HAS_CONTROLLER_PLATFORM]->(p)
