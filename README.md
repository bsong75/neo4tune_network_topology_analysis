# Network Topology Analysis

A graph-based IT infrastructure analysis tool that identifies critical nodes and single points of failure using Neo4j, Flask, and React.

![Network Topology Analysis - Dark Mode](network_topo.png)

## Overview

This application models IT infrastructure networks (servers, routers, switches, firewalls, load balancers) as a graph in Neo4j, then runs a three-phase criticality analysis to find the most critical nodes whose failure would cause maximum network disruption.

## Architecture

| Service | Technology | Port |
|---------|-----------|------|
| Database | Neo4j 5 + Graph Data Science + APOC | 7479 (browser), 7692 (bolt) |
| Backend | Flask / Python | 5003 |
| Frontend | React 19 + Vite | 3008 |

All three services are orchestrated with Docker Compose.

### System Architecture

```mermaid
graph LR
    subgraph Client["Frontend :3008"]
        UI["React 19 + Vite"]
        FG["Force Graph 2D"]
        UI --> FG
    end

    subgraph Server["Backend :5003"]
        API["Flask API"]
        GB["Graph Builder"]
        CA["Criticality Analyzer"]
        API --> GB
        API --> CA
    end

    subgraph DB["Database :7479"]
        N4J["Neo4j 5"]
        GDS["Graph Data Science"]
        APOC["APOC"]
        N4J --- GDS
        N4J --- APOC
    end

    UI -- "REST /api/*" --> API
    GB -- "Bolt :7692" --> N4J
    CA -- "Bolt :7692" --> N4J

    style Client fill:#161622,stroke:#FF00FF,color:#e0e0f0
    style Server fill:#161622,stroke:#00E5FF,color:#e0e0f0
    style DB fill:#161622,stroke:#39FF14,color:#e0e0f0
```

### Criticality Analysis Algorithm

```mermaid
graph TD
    START["Input Graph<br/>Devices + Links"] --> P1

    subgraph P1["Phase 1: Graph Metrics"]
        DEG["Degree Centrality<br/>connections / max_connections"]
        BET["Betweenness Centrality<br/>Brandes' Algorithm O(VE)"]
    end

    P1 --> P2

    subgraph P2["Phase 2: Articulation Points"]
        TAR["Tarjan's Algorithm O(V+E)<br/>DFS with discovery time<br/>and low-link values"]
    end

    P2 --> P3

    subgraph P3["Phase 3: Cascade Simulation"]
        SIM["For each node:<br/>1. Remove node<br/>2. BFS from entry router<br/>3. Count unreachable nodes"]
    end

    P3 --> SCORE["Final Score =<br/>25% degree +<br/>30% betweenness +<br/>20% articulation +<br/>25% cascade"]

    SCORE --> ZONE["Group adjacent critical nodes<br/>into CriticalZone clusters"]

    style P1 fill:#161622,stroke:#00E5FF,color:#e0e0f0
    style P2 fill:#161622,stroke:#FF00FF,color:#e0e0f0
    style P3 fill:#161622,stroke:#FF6F00,color:#e0e0f0
    style SCORE fill:#161622,stroke:#FF003C,color:#e0e0f0
    style ZONE fill:#161622,stroke:#FFEA00,color:#e0e0f0
```

### Graph Data Model

```mermaid
graph LR
    R["Router"] -- "CONNECTS_TO" --> S["Switch"]
    S -- "CONNECTS_TO" --> SRV["Server"]
    FW["Firewall"] -- "CONNECTS_TO" --> R
    LB["LoadBalancer"] -- "CONNECTS_TO" --> SRV

    SRV -. "CRITICAL_PATH" .-> FW
    FW -. "IDENTIFIED_IN" .-> CZ["CriticalZone"]
    SRV -. "IDENTIFIED_IN" .-> CZ

    style R fill:#161622,stroke:#FF00FF,color:#FF00FF
    style S fill:#161622,stroke:#39FF14,color:#39FF14
    style SRV fill:#161622,stroke:#00E5FF,color:#00E5FF
    style FW fill:#161622,stroke:#FF6F00,color:#FF6F00
    style LB fill:#161622,stroke:#FFEA00,color:#FFEA00
    style CZ fill:#161622,stroke:#FF003C,color:#FF003C
```

## How It Works

### Data Ingestion

Upload two CSV files through the bottom drawer's Upload tab:
1. **Devices CSV** -- each row becomes a node (Server, Router, Switch, Firewall, or LoadBalancer)
2. **Links CSV** -- each row becomes a CONNECTS_TO relationship between two devices

Alternatively, click "Sample" in the toolbar to load the built-in dataset (35 devices, 44 links).

### Three-Phase Criticality Analysis

**Phase 1 -- Graph Metrics**
Computes degree centrality and betweenness centrality (Brandes' algorithm) for every device node.

**Phase 2 -- Articulation Point Detection**
Uses Tarjan's algorithm to find nodes whose removal disconnects the network graph.

**Phase 3 -- Cascade Failure Simulation**
For each node, simulates its removal and runs BFS from the edge router to count how many nodes become unreachable.

**Final Score** -- Weighted composite: 25% degree centrality + 30% betweenness centrality + 20% articulation point flag + 25% cascade impact. Nodes above the threshold are grouped into CriticalZone clusters.

## Getting Started

### Prerequisites

- Docker and Docker Compose

### Run the Application

```bash
docker compose up --build
```

Once all services are healthy, open **http://localhost:3008** in your browser.

### Usage

1. **Load data** -- Click "Sample" in the toolbar to load the example topology, or use the Upload tab in the bottom drawer
2. **Run analysis** -- Click "Analyze" in the toolbar or use the Analysis tab for threshold control
3. **Explore results** -- Critical nodes glow red, articulation points show a red diamond marker
4. **Review details** -- Click any node to see its properties, criticality score, and cascade impact
5. **Export** -- Click "Export" for an Excel report with device scores and zone summaries

### Graph Interactions

- **Click a node or link** to view properties in the detail panel
- **Click a critical zone** in the bottom drawer to zoom into that zone's cluster
- **Drag a node** to pin it; right-click to unpin or remove
- **Search** by hostname, IP address, device type, or model
- **Resize the bottom drawer** by dragging its top edge (120-500px)
- **Toggle dark/light theme** with the sun/moon button

### Sample Data

The included sample dataset represents a small enterprise data center with 35 devices and 44 links:

- **Core**: 2 core routers, 1 edge router, 1 WAN router
- **Security**: 1 perimeter firewall, 1 internal firewall, 1 DMZ firewall
- **Switching**: 2 core switches, 2 distribution switches, 6 access switches
- **Services**: 2 load balancers, 16 servers (web, app, database, mail, DNS, monitoring, backup, VPN, logging)

Designed single-points-of-failure:
- **DEV-FW01** (perimeter firewall) -- all traffic funnels through it
- **DEV-FW03 / DEV-SW09** -- sole path to the DMZ segment
- **DEV-SW03 / DEV-SW04** -- distribution switches serving entire subtrees

### Neo4j Browser

Access the Neo4j browser directly at **http://localhost:7479** (credentials: neo4j / password).

## API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| POST | /api/ingest/preview | Parse uploaded file for column mapping |
| POST | /api/ingest/mapped | Apply mapping and ingest |
| POST | /api/ingest/sample | Load sample topology |
| POST | /api/ingest/clear | Clear all data |
| POST | /api/analyze/run | Run criticality analysis |
| GET | /api/analyze/stats | Get analysis statistics |
| GET | /api/analyze/export | Export results as Excel |
| GET | /api/graph/full | Get complete graph |
| GET | /api/graph/zone/:id | Get critical zone cluster |
| GET | /api/graph/search?q= | Search devices |
| GET | /api/graph/zones | List critical zones |
| GET | /api/graph/critical | Get top critical nodes |
| GET | /api/graph/schema | Get graph schema |

## Project Structure

```
neo4tune_network_topoloy_analysis/
  docker-compose.yml
  server/
    app.py                        # Flask entry point
    db_client.py                  # Neo4j driver singleton
    graph_builder.py              # Device/link ingestion and parsing
    criticality_analyzer.py       # Three-phase criticality analysis
    routes/
      ingest.py                   # Upload and data management endpoints
      analyze.py                  # Analysis and export endpoints
      graph.py                    # Graph query endpoints
    sample_data/
      sample_devices.csv          # 35 network devices
      sample_links.csv            # 44 network links
  client/
    src/
      App.jsx                     # Main app with toolbar + drawer layout
      api.js                      # Axios API client
      constants.js                # Node colors, icons, sizes
      hooks/
        useGraphData.js           # Graph state management
      components/
        Toolbar.jsx               # Top toolbar with search and actions
        BottomDrawer.jsx          # Collapsible tabbed bottom panel
        GraphCanvas.jsx           # Force-directed graph with criticality glow
        NodeDetail.jsx            # Node/link property inspector
        StatsPanel.jsx            # Network statistics
        AnalysisPanel.jsx         # Analysis controls and threshold
        UploadPanel.jsx           # Device/link file upload with mapping
        CriticalNodesList.jsx     # Ranked critical nodes list
```
