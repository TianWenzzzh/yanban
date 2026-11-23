type Name = 'search' | 'list' | 'grid' | 'refresh' | 'download' | 'theme' | 'density' | 'command'

const PATHS: Record<Name, string> = {
  search: 'M10.5 3a7.5 7.5 0 1 0 4.6 13.4l4.2 4.2 1.4-1.4-4.2-4.2A7.5 7.5 0 0 0 10.5 3zm0 2a5.5 5.5 0 1 1 0 11 5.5 5.5 0 0 1 0-11z',
  list: 'M4 5h16v2H4zm0 6h16v2H4zm0 6h16v2H4z',
  grid: 'M4 4h7v7H4zm9 0h7v7h-7zM4 13h7v7H4zm9 0h7v7h-7z',
  refresh: 'M12 5a7 7 0 0 1 6.3 4H16v2h6V5h-2v2.1A9 9 0 0 0 3 12h2a7 7 0 0 1 7-7zm-7 8H3v6h2v-2.1A9 9 0 0 0 21 12h-2a7 7 0 0 1-12.3 4H9v-2z',
  download: 'M11 3h2v9l3.5-3.5 1.4 1.4L12 15.8 6.1 9.9l1.4-1.4L11 12zM4 17h16v2H4z',
  theme: 'M12 3a9 9 0 1 0 0 18V3zm0 2v14a7 7 0 0 1 0-14z',
  density: 'M4 4h16v3H4zm0 6.5h16v3H4zm0 6.5h16v3H4z',
  command: 'M9 3a3 3 0 1 1-3 3h3V3zm6 0a3 3 0 1 0 3 3h-3V3zM9 21a3 3 0 1 0-3-3h3v3zm6 0a3 3 0 1 1 3-3h-3v3zM9 9h6v6H9z',
}

/** Inline SVG so rail/utility icons never depend on font glyph coverage. */
export default function Icon({ name }: { name: Name }) {
  return (
    <svg className="shell__icon" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false">
      <path d={PATHS[name]} fill="currentColor" />
    </svg>
  )
}