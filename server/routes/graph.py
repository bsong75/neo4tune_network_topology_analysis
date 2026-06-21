from flask import Blueprint, jsonify, request
from db_client import get_driver

graph_bp = Blueprint('graph', __name__)

NODE_COLORS = {
    'Server': '#A8A8A8',
    'Router': '#D0D0D0',
    'Switch': '#787878',
    'Firewall': '#606060',
    'LoadBalancer': '#909090',
    'CriticalZone': '#FF4444',
}

NODE_SIZES = {
    'CriticalZone': 14,
    'Router': 12,
    'Firewall': 11,
    'Switch': 10,
    'LoadBalancer': 10,
    'Server': 8,
}


def node_to_dict(node):
    """Convert a Neo4j node to a dict for react-force-graph."""
    labels = list(node.labels)
    label = labels[0] if labels else 'Unknown'
    props = {}
    for key, val in dict(node).items():
        if key == 'created_at':
            continue
        if hasattr(val, 'isoformat'):
            props[key] = val.isoformat()
        else:
            props[key] = val
    return {
        'id': node.element_id,
        'label': label,
        'properties': props,
        'color': NODE_COLORS.get(label, '#999999'),
        'val': NODE_SIZES.get(label, 6),
    }


def run_and_collect(session, cypher, **params):
    """Run Cypher and return {nodes, links}."""
    nodes_map = {}
    links = []
    result = session.run(cypher, **params)
    for record in result:
        n = record.get('n')
        r = record.get('r')
        m = record.get('m')
        if n is not None:
            nodes_map[n.element_id] = node_to_dict(n)
        if m is not None:
            nodes_map[m.element_id] = node_to_dict(m)
        if r is not None:
            link_data = {
                'source': r.start_node.element_id,
                'target': r.end_node.element_id,
                'type': r.type,
            }
            if r.type == 'CRITICAL_PATH':
                link_data['score'] = r.get('score', None)
                link_data['method'] = r.get('method', None)
            if r.type == 'CONNECTS_TO':
                link_data['bandwidth_mbps'] = r.get('bandwidth_mbps', None)
                link_data['latency_ms'] = r.get('latency_ms', None)
                link_data['link_type'] = r.get('link_type', None)
                link_data['redundant'] = r.get('redundant', None)
            links.append(link_data)
    return {'nodes': list(nodes_map.values()), 'links': links}


@graph_bp.route('/graph/full')
def get_full_graph():
    """Get the complete topology graph.
    ---
    tags:
      - Graph
    parameters:
      - name: limit
        in: query
        type: integer
        default: 500
    responses:
      200:
        description: Full graph data
    """
    driver = get_driver()
    limit = request.args.get('limit', 500, type=int)
    with driver.session() as session:
        data = run_and_collect(session, """
            MATCH (n)
            OPTIONAL MATCH (n)-[r]->(m)
            RETURN n, r, m
            LIMIT $limit
        """, limit=limit)
    return jsonify(data)


@graph_bp.route('/graph/zone/<zone_id>')
def get_zone_cluster(zone_id):
    """Get all devices in a critical zone.
    ---
    tags:
      - Graph
    parameters:
      - name: zone_id
        in: path
        type: string
        required: true
    responses:
      200:
        description: Critical zone cluster graph data
    """
    driver = get_driver()
    with driver.session() as session:
        data = run_and_collect(session, """
            MATCH (cz:CriticalZone {zone_id: $zone_id})<-[:IDENTIFIED_IN]-(d)
            OPTIONAL MATCH (d)-[rel:CONNECTS_TO]-(neighbor)
            RETURN d AS n, rel AS r, neighbor AS m
            UNION
            MATCH (cz:CriticalZone {zone_id: $zone_id})<-[idn:IDENTIFIED_IN]-(d)
            RETURN d AS n, idn AS r, cz AS m
            UNION
            MATCH (cz:CriticalZone {zone_id: $zone_id})<-[:IDENTIFIED_IN]-(d1)-[cp:CRITICAL_PATH]-(d2)-[:IDENTIFIED_IN]->(cz)
            RETURN d1 AS n, cp AS r, d2 AS m
        """, zone_id=zone_id)
    return jsonify(data)


@graph_bp.route('/graph/search')
def search_devices():
    """Search devices by hostname, IP, type, device_id.
    ---
    tags:
      - Graph
    parameters:
      - name: q
        in: query
        type: string
        required: true
    responses:
      200:
        description: Search results as graph data
    """
    q = request.args.get('q', '')
    if not q:
        return jsonify({'nodes': [], 'links': []})
    driver = get_driver()
    with driver.session() as session:
        data = run_and_collect(session, """
            MATCH (d)
            WHERE (d:Server OR d:Router OR d:Switch OR d:Firewall OR d:LoadBalancer)
              AND (toLower(d.hostname) CONTAINS $q
                   OR toLower(d.ip_address) CONTAINS $q
                   OR toLower(d.device_id) CONTAINS $q
                   OR toLower(d.model) CONTAINS $q
                   OR toLower(d.role) CONTAINS $q
                   OR toLower(d.layer) CONTAINS $q)
            OPTIONAL MATCH (d)-[rel]->(m)
            RETURN d AS n, rel AS r, m
        """, q=q.lower())
    return jsonify(data)


@graph_bp.route('/graph/zones')
def list_zones():
    """List all critical zones with member details.
    ---
    tags:
      - Graph
    responses:
      200:
        description: List of critical zones
    """
    driver = get_driver()
    with driver.session() as session:
        result = session.run("""
            MATCH (cz:CriticalZone)<-[:IDENTIFIED_IN]-(d)
            WITH cz, collect({
                device_id: d.device_id,
                hostname: d.hostname,
                type: labels(d)[0],
                criticality_score: d.criticality_score,
                is_articulation_point: d.is_articulation_point,
                cascade_impact: d.cascade_impact
            }) AS members
            RETURN cz.zone_id AS zone_id, cz.member_count AS member_count,
                   cz.criticality_score AS criticality_score,
                   cz.failure_impact AS failure_impact, members
            ORDER BY cz.criticality_score DESC
        """)
        zones = []
        for rec in result:
            zones.append({
                'zone_id': rec['zone_id'],
                'member_count': rec['member_count'],
                'criticality_score': rec['criticality_score'],
                'failure_impact': rec['failure_impact'],
                'members': rec['members'],
            })
    return jsonify({'zones': zones})


@graph_bp.route('/graph/critical')
def get_critical_nodes():
    """Get top N most critical nodes.
    ---
    tags:
      - Graph
    parameters:
      - name: limit
        in: query
        type: integer
        default: 20
    responses:
      200:
        description: Ranked critical nodes
    """
    driver = get_driver()
    limit = request.args.get('limit', 20, type=int)
    with driver.session() as session:
        result = session.run("""
            MATCH (d)
            WHERE d.criticality_score IS NOT NULL
            RETURN d.device_id AS device_id, d.hostname AS hostname,
                   d.ip_address AS ip_address,
                   labels(d)[0] AS type, d.criticality_score AS score,
                   d.is_articulation_point AS is_ap,
                   d.cascade_impact AS cascade_impact,
                   d.betweenness_centrality AS betweenness,
                   d.degree_centrality AS degree_centrality
            ORDER BY d.criticality_score DESC
            LIMIT $limit
        """, limit=limit)
        nodes = [record.data() for record in result]
    return jsonify({'nodes': nodes})


@graph_bp.route('/graph/schema')
def get_schema():
    """Return available node labels and relationship types.
    ---
    tags:
      - Graph
    responses:
      200:
        description: Schema information
    """
    driver = get_driver()
    with driver.session() as session:
        labels_result = session.run("MATCH (n) RETURN DISTINCT labels(n) AS label")
        labels = []
        for record in labels_result:
            for lbl in record['label']:
                if lbl not in labels:
                    labels.append(lbl)
        rel_result = session.run("MATCH ()-[r]->() RETURN DISTINCT type(r) AS relationshipType")
        rel_types = [record['relationshipType'] for record in rel_result]
    return jsonify({
        'nodeLabels': labels,
        'relationshipTypes': rel_types,
        'nodeColors': NODE_COLORS,
    })
