export function Logo({ size = 36, variant = 'full' }) {
  const isLight = variant === 'light';
  const ringColor = isLight ? '#FFFFFF' : '#0F2F5E';
  const textColor = isLight ? '#FFFFFF' : '#0F2F5E';

  return (
    <div className="inline-flex items-center gap-3 select-none">
      <svg
        width={size}
        height={size}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <circle cx="20" cy="20" r="18" stroke={ringColor} strokeWidth="1.5" />
        <circle
          cx="20"
          cy="20"
          r="14.5"
          stroke={ringColor}
          strokeWidth="1"
          strokeOpacity="0.65"
        />
        <path
          d="M14 28V12H21.2C24.2 12 26 13.7 26 16.4C26 18.6 24.7 20.1 22.5 20.6L26.5 28H22.8L19.3 21.1H17.2V28H14ZM17.2 18.5H20.8C22.2 18.5 23 17.7 23 16.5C23 15.3 22.2 14.5 20.8 14.5H17.2V18.5Z"
          fill={ringColor}
        />
        <circle cx="26.5" cy="12.5" r="2.2" fill="#F47B2A" />
      </svg>

      {variant !== 'mark' && (
        <div className="flex flex-col leading-none">
          <span
            className="font-bold tracking-wider"
            style={{ color: '#F47B2A', fontSize: Math.round(size * 0.45) }}
          >
            RRR
          </span>
          <span
            className="font-semibold tracking-[0.22em]"
            style={{ color: textColor, fontSize: Math.round(size * 0.28) }}
          >
            AI
          </span>
        </div>
      )}
    </div>
  );
}
