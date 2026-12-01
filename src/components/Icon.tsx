type Name = 'search' | 'list' | 'grid' | 'refresh' | 'download' | 'theme' | 'density' | 'command' | 'chart' | 'map' | 'chat' | 'book' | 'plus' | 'trash' | 'gear' | 'flow' | 'columns' | 'canvas'

const PATHS: Record<Name, string> = {
  search: 'M10.5 3a7.5 7.5 0 1 0 4.6 13.4l4.2 4.2 1.4-1.4-4.2-4.2A7.5 7.5 0 0 0 10.5 3zm0 2a5.5 5.5 0 1 1 0 11 5.5 5.5 0 0 1 0-11z',
  list: 'M4 5h16v2H4zm0 6h16v2H4zm0 6h16v2H4z',
  grid: 'M4 4h7v7H4zm9 0h7v7h-7zM4 13h7v7H4zm9 0h7v7h-7z',
  refresh: 'M12 5a7 7 0 0 1 6.3 4H16v2h6V5h-2v2.1A9 9 0 0 0 3 12h2a7 7 0 0 1 7-7zm-7 8H3v6h2v-2.1A9 9 0 0 0 21 12h-2a7 7 0 0 1-12.3 4H9v-2z',
  download: 'M11 3h2v9l3.5-3.5 1.4 1.4L12 15.8 6.1 9.9l1.4-1.4L11 12zM4 17h16v2H4z',
  theme: 'M12 3a9 9 0 1 0 0 18V3zm0 2v14a7 7 0 0 1 0-14z',
  density: 'M4 4h16v3H4zm0 6.5h16v3H4zm0 6.5h16v3H4z',
  command: 'M9 3a3 3 0 1 1-3 3h3V3zm6 0a3 3 0 1 0 3 3h-3V3zM9 21a3 3 0 1 0-3-3h3v3zm6 0a3 3 0 1 1 3-3h-3v3zM9 9h6v6H9z',
  chart: 'M4 20V10h3v10zm6.5 0V4h3v16zm6.5 0v-7h3v7z',
  map: 'M12 2l4 4-4 4-4-4zm-8 10l4 4-4 4-4-4zm16 0l4 4-4 4-4-4zm-8 2l3 3-3 3-3-3z',
  chat: 'M4 4h16v12H8l-4 4zm4 4v2h8V8zm0 4v2h5v-2z',
  book: 'M12 5c-2-1.5-4.5-2-8-2v16c3.5 0 6 .5 8 2 2-1.5 4.5-2 8-2V3c-3.5 0-6 .5-8 2zm0 2.2c1.6-1 3.6-1.5 6-1.6v11.8c-2.4.1-4.4.6-6 1.6z',
  plus: 'M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6z',
  trash: 'M9 3h6l1 2h4v2H4V5h4zm-3 6h12l-1 12H7zm3 2v8h2v-8zm4 0v8h2v-8z',
  gear: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zm0 2a2 2 0 1 1 0 4 2 2 0 0 1 0-4zm-1.5-7h3l.4 2.6 1.5.6 2.2-1.5 2.1 2.1-1.5 2.2.6 1.5 2.6.4v3l-2.6.4-.6 1.5 1.5 2.2-2.1 2.1-2.2-1.5-1.5.6-.4 2.6h-3l-.4-2.6-1.5-.6-2.2 1.5-2.1-2.1 1.5-2.2-.6-1.5-2.6-.4v-3l2.6-.4.6-1.5-1.5-2.2 2.1-2.1 2.2 1.5 1.5-.6z',
  flow: 'M2 10h5v4H2zm7-7h5v4H9zm0 14h5v4H9zm8-7h5v4h-5zM7 11h2v2H7zm4-4h2v2h-2zm0 10h2v2h-2zm4-4h2v2h-2z',
  columns: 'M4 4h7v16H4zm9 0h7v10h-7z',
  canvas: 'M4 4h16v16H4zm2 2v12h12V6zm2 2h8v2H8zm0 4h8v2H8zm0 4h5v2H8z',
}

/** Inline SVG so rail/utility icons never depend on font glyph coverage. */
export default function Icon({ name }: { name: Name }) {
  return (
    <svg className="shell__icon" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false">
      <path d={PATHS[name]} fill="currentColor" />
    </svg>
  )
}