# Elpis: Disaster Relief Supply Chain &amp; Priority Allocator
Elpis is a command-line disaster logistics and resource allocation engine built in Python for the Computational Thinking and Programming (2026CSAE100) collaborative project at Bennett University. It eliminates ad hoc distribution bottlenecks during natural disasters by ranking affected zones with a multi-factor urgency score, proportionally allocating scarce warehouse inventory, and scheduling road-adjusted dispatch ETAs.

Table of Contents

Problem Statement
Key Features
Mathematical & Computational Models
Project Structure
Problem Statement

During large-scale natural disasters, relief agencies manage limited stockpiles of essential supplies (water packs, medical kits, food rations, emergency tents) across multiple affected regions. Manual distribution frequently leads to resource bottlenecks, delays in severely affected areas, and stockouts in isolated zones.

Elpis enforces a deterministic, rule-based allocation workflow so municipal disaster management cells and logistics coordinators can distribute supplies fairly and transparently.

Key Features

Persistent CSV Database Layer: Reads and writes structured records across zones.csv, inventory.csv, and dispatches.csv using Python's csv module.
Interactive CLI & Input Sanitization: An 8-option menu system guarded by strict boundary checks and try-except exception handling to prevent runtime crashes.
Dynamic Inventory Management: View real-time stock levels, add new relief items, or restock existing items using case-insensitive matching.
Multi-Factor Urgency Ranking: Evaluates and ranks disaster zones based on severity, vulnerability, population-to-accessibility ratio, and days since the last supply drop.
Constrained Proportional Allocation: Prevents stockout bias by distributing limited warehouse inventory proportionally across ranked zones while tracking unmet demand.
Road-Adjusted ETA Scheduler: Uses datetime and timedelta to calculate realistic arrival timestamps penalized by road accessibility ratings.
Analytics & Visualization: Aggregates regional risk statistics by severity tier with Pandas and renders stacked bar charts comparing allocated vs. unmet demand with Matplotlib.
Mathematical & Computational Models

1. Weighted Urgency Score (
U
i
)

Each registered disaster zone is assigned a normalized priority score:

U
i
=
(
S
i
×
0.35
)
+
(
V
i
×
0.25
)
+
(
P
i
A
i
×
1000
×
0.20
)
+
(
D
i
×
0.20
)

S
i
: Severity Rating (
1
--
10
)
V
i
: Vulnerability Index (
1
--
10
)
P
i
: Total Affected Population
A
i
: Road Accessibility Index (
1
=
Blocked
,
5
=
Fully Open
)
D
i
: Days Since Last Supply Drop
2. Constrained Proportional Distribution

For each supply item, cumulative demand across all zones is compared against available warehouse stock:

When 
Total Demand
>
Available Stock
: 
Allocated
i
=
⌊
Zone Demand
i
Total Demand
×
Available Stock
⌋
Unmet demand is tracked explicitly per zone using 
⌈
Zone Demand
i
−
Allocated
i
⌉
.
3. Accessibility-Adjusted Transit ETA

Total Transit Hours
=
2.0
+
(
5
−
A
i
)
×
2.0

Project Structure

Elpis/
│
├── data/
│   ├── zones.csv          # Registered disaster zones and risk metrics
│   ├── inventory.csv      # Warehouse stock levels and per-1000 requirements
│   └── dispatches.csv     # Generated dispatch schedule and transit ETAs
│
├── main.py                # Complete CLI application and computational modules
└── README.md              # Project documentation
CSV Schema Reference

data/zones.csv: zone_id,zone_name,severity,vulnerability,population,accessibility,days_since_drop
data/inventory.csv: item_id,item_name,unit,available_qty,required_per_1000
data/dispatches.csv: dispatch_id,zone_id,item_id,allocated_qty,dispatch_time,eta_time
