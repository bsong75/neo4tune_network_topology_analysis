import io
from flask import Blueprint, request, jsonify, Response
from openpyxl import Workbook
from db_client import get_driver
from criticality_analyzer import run_analysis, get_stats

analyze_bp = Blueprint('analyze', __name__)


@analyze_bp.route('/analyze/run', methods=['POST'])
def analyze():
    """Run criticality analysis.
    ---
    tags:
      - Analysis
    parameters:
      - name: body
        in: body
        schema:
          type: object
          properties:
            critical_threshold:
              type: number
              default: 0.5
    responses:
      200:
        description: Analysis results
    """
    config = request.get_json() or {}
    driver = get_driver()
    result = run_analysis(driver, config)
    return jsonify(result)


@analyze_bp.route('/analyze/stats')
def stats():
    """Get analysis statistics.
    ---
    tags:
      - Analysis
    responses:
      200:
        description: Analysis statistics
    """
    driver = get_driver()
    return jsonify(get_stats(driver))


@analyze_bp.route('/analyze/export')
def export_excel():
    """Export analysis results as Excel with two sheets.
    ---
    tags:
      - Analysis
    produces:
      - application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
    responses:
      200:
        description: Excel file with All Devices and Critical Zones sheets
    """
    driver = get_driver()
    with driver.session() as session:
        result = session.run("""
            MATCH (d)
            WHERE d:Server OR d:Router OR d:Switch OR d:Firewall OR d:LoadBalancer
            OPTIONAL MATCH (d)-[:IDENTIFIED_IN]->(cz:CriticalZone)
            RETURN d.device_id AS device_id,
                   labels(d)[0] AS type,
                   d.hostname AS hostname,
                   d.ip_address AS ip_address,
                   d.model AS model,
                   d.role AS role,
                   d.layer AS layer,
                   d.zone AS zone,
                   d.status AS status,
                   d.criticality_score AS criticality_score,
                   d.is_articulation_point AS is_articulation_point,
                   d.cascade_impact AS cascade_impact,
                   d.betweenness_centrality AS betweenness_centrality,
                   d.degree_centrality AS degree_centrality,
                   cz.zone_id AS critical_zone_id
            ORDER BY d.criticality_score DESC
        """)
        all_rows = [record.data() for record in result]

    if not all_rows:
        return jsonify({'error': 'No devices found'}), 404

    # Build zone summaries
    zones = {}
    for row in all_rows:
        zid = row.get('critical_zone_id')
        if not zid:
            continue
        if zid not in zones:
            zones[zid] = {
                'zone_id': zid,
                'devices': [],
                'types': set(),
                'total_cascade': 0,
                'max_criticality': 0,
            }
        z = zones[zid]
        z['devices'].append(row['device_id'])
        z['types'].add(row['type'])
        z['total_cascade'] += row.get('cascade_impact') or 0
        score = row.get('criticality_score') or 0
        if score > z['max_criticality']:
            z['max_criticality'] = score

    zone_rows = []
    for z in sorted(zones.values(), key=lambda x: x['zone_id']):
        zone_rows.append({
            'zone_id': z['zone_id'],
            'member_count': len(z['devices']),
            'device_types': ', '.join(sorted(z['types'])),
            'max_criticality_score': round(z['max_criticality'], 4),
            'total_cascade_impact': z['total_cascade'],
            'device_ids': ', '.join(z['devices']),
        })

    wb = Workbook()

    ws1 = wb.active
    ws1.title = 'All Devices'
    headers1 = list(all_rows[0].keys())
    ws1.append(headers1)
    for row in all_rows:
        ws1.append([row.get(h) for h in headers1])

    ws2 = wb.create_sheet('Critical Zones')
    if zone_rows:
        headers2 = list(zone_rows[0].keys())
        ws2.append(headers2)
        for row in zone_rows:
            ws2.append([row.get(h) for h in headers2])

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return Response(
        output.getvalue(),
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': 'attachment; filename=network_criticality_results.xlsx'},
    )
