import { NODE_COLORS } from '../constants';

const FIELD_LABELS = {
  device_id: 'Device ID',
  hostname: 'Hostname',
  ip_address: 'IP Address',
  model: 'Model',
  role: 'Role',
  layer: 'Layer',
  zone: 'Zone',
  datacenter: 'Datacenter',
  status: 'Status',
  criticality_score: 'Criticality Score',
  is_articulation_point: 'Articulation Point',
  cascade_impact: 'Cascade Impact',
  betweenness_centrality: 'Betweenness Centrality',
  degree_centrality: 'Degree Centrality',
  zone_id: 'Zone ID',
  member_count: 'Member Count',
  failure_impact: 'Failure Impact',
  bandwidth_mbps: 'Bandwidth (Mbps)',
  latency_ms: 'Latency (ms)',
  link_type: 'Link Type',
  redundant: 'Redundant',
};

export default function NodeDetail({ node, link, onClose, theme }) {
  if (!node && !link) return null;

  if (link) {
    const props = {};
    if (link.type) props.type = link.type;
    if (link.bandwidth_mbps != null) props.bandwidth_mbps = link.bandwidth_mbps;
    if (link.latency_ms != null) props.latency_ms = link.latency_ms;
    if (link.link_type) props.link_type = link.link_type;
    if (link.redundant != null) props.redundant = String(link.redundant);
    if (link.score != null) props.score = link.score;
    if (link.method) props.method = link.method;

    const entries = Object.entries(props);

    return (
      <div style={{
        position: 'absolute',
        top: '12px',
        right: '12px',
        width: '260px',
        background: 'var(--bg-panel)',
        border: '1px solid var(--border-color)',
        borderRadius: '6px',
        padding: '12px',
        zIndex: 15,
        boxShadow: '0 4px 12px rgba(0,0,0,0.3)',
      }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
          <span style={{ fontSize: '12px', fontWeight: 'bold', color: 'var(--text-primary)' }}>
            Link: {link.type}
          </span>
          <button onClick={onClose} style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', fontSize: '16px' }}>
            x
          </button>
        </div>
        <table style={{ width: '100%', fontSize: '12px' }}>
          <tbody>
            {entries.map(([key, value]) => (
              <tr key={key}>
                <td style={{ color: 'var(--text-dim)', padding: '3px 8px 3px 0', verticalAlign: 'top' }}>
                  {FIELD_LABELS[key] || key}
                </td>
                <td style={{ color: 'var(--text-primary)', padding: '3px 0', wordBreak: 'break-all' }}>
                  {String(value)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }

  const entries = Object.entries(node.properties || {}).filter(
    ([key]) => key !== 'created_at'
  );

  return (
    <div style={{
      position: 'absolute',
      top: '12px',
      right: '12px',
      width: '280px',
      background: 'var(--bg-panel)',
      border: '1px solid var(--border-color)',
      borderRadius: '6px',
      padding: '12px',
      zIndex: 15,
      boxShadow: '0 4px 12px rgba(0,0,0,0.3)',
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
        <span style={{
          background: NODE_COLORS[theme || 'dark']?.[node.label] || '#999',
          padding: '2px 8px',
          borderRadius: '4px',
          fontSize: '12px',
          fontWeight: 'bold',
          color: '#fff',
        }}>
          {node.label}
        </span>
        <button onClick={onClose} style={{ background: 'none', border: 'none', color: 'var(--text-muted)', cursor: 'pointer', fontSize: '16px' }}>
          x
        </button>
      </div>
      <table style={{ width: '100%', fontSize: '12px' }}>
        <tbody>
          {entries.map(([key, value]) => (
            <tr key={key}>
              <td style={{ color: 'var(--text-dim)', padding: '3px 8px 3px 0', verticalAlign: 'top' }}>
                {FIELD_LABELS[key] || key}
              </td>
              <td style={{ color: 'var(--text-primary)', padding: '3px 0', wordBreak: 'break-all' }}>
                {typeof value === 'boolean' ? (value ? 'Yes' : 'No') :
                 typeof value === 'number' ? (Number.isInteger(value) ? value : value.toFixed(4)) :
                 String(value)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
