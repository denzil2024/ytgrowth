/* Attribution line for pages that show YouTube Data API data (the free
   channel audit and the channel stats checker), per the API's terms. */
const SANS = "'Plus Jakarta Sans', system-ui, sans-serif"

export default function DataFromYouTube({ style }) {
  return (
    <p style={{ fontFamily: SANS, fontSize: 12.5, color: 'var(--yte-muted, #8a8378)', lineHeight: 1.6, ...style }}>
      Data from YouTube, via the YouTube Data API. See the{' '}
      <a href="https://www.youtube.com/t/terms" target="_blank" rel="noopener noreferrer" style={{ color: 'var(--yte-soft, #5c574e)', fontWeight: 600 }}>YouTube Terms of Service</a>
      {' '}and the{' '}
      <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer" style={{ color: 'var(--yte-soft, #5c574e)', fontWeight: 600 }}>Google Privacy Policy</a>.
    </p>
  )
}
