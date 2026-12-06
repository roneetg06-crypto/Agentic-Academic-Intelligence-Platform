export function AdityaUniversityLogo({ size = 38 }) {
  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <svg
        width={size}
        height={size}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <circle cx="20" cy="20" r="18" stroke="#0B3B78" strokeWidth="1.75" />
        <circle cx="20" cy="20" r="10.5" fill="#F57C00" fillOpacity="0.14" stroke="#F57C00" strokeWidth="1.5" />
        <circle cx="20" cy="20" r="5" fill="#0B3B78" />
        <path
          d="M20 4V8M20 32V36M4 20H8M32 20H36M8.7 8.7L11.5 11.5M28.5 28.5L31.3 31.3M31.3 8.7L28.5 11.5M11.5 28.5L8.7 31.3"
          stroke="#F57C00"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
      </svg>
      <div className="flex flex-col leading-none">
        <span
          className="font-bold tracking-wider"
          style={{ color: '#F57C00', fontSize: Math.round(size * 0.34) }}
        >
          ADITYA
        </span>
        <span
          className="font-bold tracking-[0.14em]"
          style={{ color: '#0B3B78', fontSize: Math.round(size * 0.27) }}
        >
          UNIVERSITY
        </span>
      </div>
    </div>
  );
}

export function CampusConnectLogo({ size = 48, variant = 'default', showAssistant = true }) {
  const isLight = variant === 'light';
  const navyOrWhite = isLight ? '#FFFFFF' : '#0B3B78';
  const orange = '#F57C00';

  return (
    <div className="inline-flex items-center gap-3 select-none">
      <svg
        width={size}
        height={size}
        viewBox="0 0 48 48"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        {/* Outer C-arc with terminal nodes */}
        <path
          d="M35 12.5A16 16 0 1 0 35 35.5"
          stroke={navyOrWhite}
          strokeWidth="2.8"
          strokeLinecap="round"
        />
        <circle cx="35" cy="12.5" r="2.6" fill={navyOrWhite} />
        <circle cx="35" cy="35.5" r="2.6" fill={navyOrWhite} />

        {/* Inner orange C-arc with terminal nodes */}
        <path
          d="M31.5 17A10.5 10.5 0 1 0 31.5 31"
          stroke={orange}
          strokeWidth="2.4"
          strokeLinecap="round"
        />
        <circle cx="31.5" cy="17" r="2.1" fill={orange} />
        <circle cx="31.5" cy="31" r="2.1" fill={orange} />

        {/* Small orange sunburst in center */}
        <circle cx="24" cy="24" r="3" fill={orange} />
        <path
          d="M24 18.5V20M24 28V29.5M18.5 24H20M28 24H29.5"
          stroke={orange}
          strokeWidth="1.5"
          strokeLinecap="round"
        />
      </svg>

      <div className="flex flex-col leading-none">
        <span
          className="font-bold tracking-wider"
          style={{ color: navyOrWhite, fontSize: Math.round(size * 0.34) }}
        >
          CAMPUS
        </span>
        <span
          className="font-bold tracking-wider"
          style={{ color: orange, fontSize: Math.round(size * 0.34) }}
        >
          CONNECT
        </span>
        {showAssistant && (
          <span
            className="mt-1 font-semibold tracking-[0.2em]"
            style={{ color: navyOrWhite, fontSize: Math.round(size * 0.22) }}
          >
            AI ASSISTANT
          </span>
        )}
      </div>
    </div>
  );
}

export function Logo({ size = 32, variant = 'mark' }) {
  if (variant === 'light') {
    return <CampusConnectLogo size={size} variant="light" />;
  }
  if (variant === 'full') {
    return <AdityaUniversityLogo size={size} />;
  }
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <path
        d="M35 12.5A16 16 0 1 0 35 35.5"
        stroke="#0B3B78"
        strokeWidth="3"
        strokeLinecap="round"
      />
      <path
        d="M31.5 17A10.5 10.5 0 1 0 31.5 31"
        stroke="#F57C00"
        strokeWidth="2.6"
        strokeLinecap="round"
      />
      <circle cx="24" cy="24" r="3.2" fill="#F57C00" />
    </svg>
  );
}
