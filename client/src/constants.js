export const NODE_COLORS = {
  dark: {
    Server: '#00E5FF',
    Router: '#FF00FF',
    Switch: '#39FF14',
    Firewall: '#FF6F00',
    LoadBalancer: '#FFEA00',
    CriticalZone: '#FF003C',
  },
  light: {
    Server: '#A8A8A8',
    Router: '#D0D0D0',
    Switch: '#787878',
    Firewall: '#606060',
    LoadBalancer: '#909090',
    CriticalZone: '#FF4444',
  },
};

export const CRITICAL_COLOR = {
  dark: '#FF003C',
  light: '#FF4444',
};

export const WARNING_COLOR = {
  dark: '#FF6F00',
  light: '#FF8844',
};

export const NODE_LABELS = {
  Server: 'SRV',
  Router: 'RTR',
  Switch: 'SW',
  Firewall: 'FW',
  LoadBalancer: 'LB',
  CriticalZone: 'CZ',
};

export const NODE_ICONS = {
  Server: '\u{1F5A5}',
  Router: '\u{1F310}',
  Switch: '\u{1F500}',
  Firewall: '\u{1F6E1}',
  LoadBalancer: '\u{2696}',
  CriticalZone: '\u{26A0}',
};

export const NODE_SIZES = {
  CriticalZone: 14,
  Router: 12,
  Firewall: 11,
  Switch: 10,
  LoadBalancer: 10,
  Server: 8,
};

export const NODE_DISPLAY_PROPERTY = {
  Server: 'hostname',
  Router: 'hostname',
  Switch: 'hostname',
  Firewall: 'hostname',
  LoadBalancer: 'hostname',
  CriticalZone: 'zone_id',
};

export const EDGE_COLORS = {
  dark: {
    CONNECTS_TO: 'rgba(0, 229, 255, 0.2)',
    CRITICAL_PATH: '#FF003C',
    IDENTIFIED_IN: '#CC0030',
  },
  light: {
    CONNECTS_TO: 'rgba(180, 180, 180, 0.4)',
    CRITICAL_PATH: '#FF4444',
    IDENTIFIED_IN: '#CC3333',
  },
};
