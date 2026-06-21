"""Ingest network topology data into Neo4j.

Devices become nodes with labels based on their type (Server, Router, Switch,
Firewall, LoadBalancer). Links become CONNECTS_TO relationships between devices.
"""

import logging
import csv
import json
import io
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

VALID_DEVICE_TYPES = {'Server', 'Router', 'Switch', 'Firewall', 'LoadBalancer'}

TARGET_DEVICE_FIELDS = [
    'device_id', 'type', 'hostname', 'ip_address', 'model',
    'role', 'layer', 'zone', 'datacenter', 'status',
]

TARGET_LINK_FIELDS = [
    'source_id', 'target_id', 'bandwidth_mbps', 'latency_ms',
    'link_type', 'redundant',
]

_indexes_created = False


def ensure_indexes(driver):
    """Create indexes and constraints for network topology."""
    global _indexes_created
    if _indexes_created:
        return

    with driver.session() as session:
        for label in VALID_DEVICE_TYPES:
            session.run(
                f"CREATE CONSTRAINT IF NOT EXISTS FOR (d:{label}) REQUIRE d.device_id IS UNIQUE"
            ).consume()
        session.run("CREATE INDEX IF NOT EXISTS FOR (cz:CriticalZone) ON (cz.zone_id)").consume()

    _indexes_created = True
    logger.info("Neo4j indexes ensured")


def ingest_devices(driver, records):
    """Ingest a list of device dicts into Neo4j.

    Each device becomes a node with a label matching its type field.
    Returns: {devices_created}
    """
    ensure_indexes(driver)
    now = datetime.now(timezone.utc).isoformat()
    devices_created = 0

    with driver.session() as session:
        for rec in records:
            device_type = str(rec.get('type', '')).strip()
            if device_type not in VALID_DEVICE_TYPES:
                logger.warning("Skipping unknown device type: %s", device_type)
                continue

            device_id = str(rec.get('device_id', '')).strip()
            if not device_id:
                continue

            session.run(f"""
                MERGE (d:{device_type} {{device_id: $device_id}})
                ON CREATE SET
                    d.hostname = $hostname,
                    d.ip_address = $ip_address,
                    d.model = $model,
                    d.role = $role,
                    d.layer = $layer,
                    d.zone = $zone,
                    d.datacenter = $datacenter,
                    d.status = $status,
                    d.created_at = $now
            """,
                device_id=device_id,
                hostname=rec.get('hostname', '').strip(),
                ip_address=rec.get('ip_address', '').strip(),
                model=rec.get('model', '').strip(),
                role=rec.get('role', '').strip(),
                layer=rec.get('layer', '').strip(),
                zone=rec.get('zone', '').strip(),
                datacenter=rec.get('datacenter', '').strip(),
                status=rec.get('status', 'active').strip(),
                now=now,
            ).consume()
            devices_created += 1

    logger.info("Ingested %d devices", devices_created)
    return {'devices_created': devices_created}


def ingest_links(driver, records):
    """Ingest a list of link dicts into Neo4j as CONNECTS_TO relationships.

    Returns: {links_created}
    """
    links_created = 0

    with driver.session() as session:
        for rec in records:
            source_id = str(rec.get('source_id', '')).strip()
            target_id = str(rec.get('target_id', '')).strip()
            if not source_id or not target_id:
                continue

            bw_str = str(rec.get('bandwidth_mbps', '0')).strip()
            try:
                bandwidth = float(bw_str)
            except ValueError:
                bandwidth = 0.0

            lat_str = str(rec.get('latency_ms', '0')).strip()
            try:
                latency = float(lat_str)
            except ValueError:
                latency = 0.0

            redundant = str(rec.get('redundant', 'false')).strip().lower()
            redundant = redundant in ('true', '1', 'yes')

            result = session.run("""
                MATCH (a {device_id: $source_id})
                MATCH (b {device_id: $target_id})
                MERGE (a)-[r:CONNECTS_TO]->(b)
                ON CREATE SET
                    r.bandwidth_mbps = $bandwidth,
                    r.latency_ms = $latency,
                    r.link_type = $link_type,
                    r.redundant = $redundant
                RETURN count(r) AS cnt
            """,
                source_id=source_id,
                target_id=target_id,
                bandwidth=bandwidth,
                latency=latency,
                link_type=rec.get('link_type', '').strip(),
                redundant=redundant,
            )
            cnt = result.single()['cnt']
            links_created += cnt

    logger.info("Ingested %d links", links_created)
    return {'links_created': links_created}


def parse_csv(file_content):
    """Parse CSV string into list of dicts."""
    reader = csv.DictReader(io.StringIO(file_content))
    return [row for row in reader]


def parse_json(file_content):
    """Parse JSON string into list of dicts."""
    data = json.loads(file_content)
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and 'records' in data:
        return data['records']
    return [data]


def parse_xlsx(file_bytes):
    """Parse Excel .xlsx bytes into list of dicts."""
    from openpyxl import load_workbook
    wb = load_workbook(filename=io.BytesIO(file_bytes), read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h).strip() if h else f"column_{i}" for i, h in enumerate(rows[0])]
    records = []
    for row in rows[1:]:
        record = {}
        for i, val in enumerate(row):
            if i < len(headers):
                record[headers[i]] = str(val).strip() if val is not None else ''
        records.append(record)
    return records


def extract_preview(records, max_rows=5):
    """Return column names and up to max_rows of sample data."""
    if not records:
        return [], []
    columns = list(records[0].keys())
    preview = records[:max_rows]
    return columns, preview


def clear_all(driver):
    """Delete all nodes and relationships."""
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n").consume()
    logger.info("Database cleared")
