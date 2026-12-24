const Svg = ({ size, children, ...rest }) => (
  <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} fill="none" stroke="currentColor" strokeWidth="1.5"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...rest}>{children}</svg>
);

/** Empty, half full, waiting, ticked. */
export const StatusIcon = ({ status }) => (
  <Svg size={16} className={`status ${status}`} strokeWidth="1.6">
    <circle cx="8" cy="8" r="6.2" fill={status === 'done' ? 'currentColor' : 'none'} />
    {status === 'in_progress' && <path d="M8 4.2a3.8 3.8 0 0 1 0 7.6z" fill="currentColor" stroke="none" />}
    {status === 'client_review' && <circle cx="8" cy="8" r="2.8" fill="currentColor" stroke="none" />}
    {status === 'done' && <path d="M5 8.2l2.1 2.1L11 6.3" stroke="#fff" />}
  </Svg>
);

export const Lock = () => (
  <Svg size={13} strokeWidth="1.3"><rect x="2.2" y="5.6" width="8.6" height="6" rx="1.4" /><path d="M4.200 5.600V4a2.300 2.300 0 0 1 4.600 0v1.600" /></Svg>
);
export const Close = () => <Svg size={14} strokeWidth="1.7"><path d="M2 2l10 10M12 2L2 12" /></Svg>;
export const UpDown = () => <Svg size={12}><path d="M3 4.500L6 1.500l3 3M3 7.500l3 3 3-3" /></Svg>;
export const Moon = () => <Svg size={17}><path d="M14.300 10.300A6.300 6.300 0 0 1 6.700 2.700a6.300 6.300 0 1 0 7.600 7.600z" /></Svg>;
export const Sun = () => (
  <Svg size={17}><circle cx="8.500" cy="8.500" r="3" /><path d="M8.500 1.500v1.600M8.500 13.900v1.600M1.500 8.500h1.600M13.900 8.500h1.600M3.600 3.600l1.100 1.100M12.300 12.300l1.100 1.100M3.600 13.400l1.100-1.100M12.300 4.700l1.100-1.100" /></Svg>
);
