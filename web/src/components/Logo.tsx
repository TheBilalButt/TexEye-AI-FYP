/** TexEye AI mark: a woven grid (warp in copper, weft muted) with an inspection "eye".
 * The subtle textile reference is used only in branding, never behind data. */
export function LogoMark({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden focusable="false" className="logo-mark">
      <rect width="32" height="32" rx="8" className="logo-bg" />
      <g strokeWidth="2" fill="none" strokeLinecap="round">
        <path d="M8 11h16M8 16h16M8 21h16" className="logo-weft" />
        <path d="M11 8v16M16 8v16M21 8v16" className="logo-warp" />
      </g>
      <circle cx="16" cy="16" r="3.2" className="logo-eye" />
    </svg>
  );
}

export function Logo() {
  return (
    <div className="logo">
      <LogoMark />
      <span className="logo-text">TexEye <b>AI</b></span>
    </div>
  );
}
