// Small inline icons, so the app needs nothing from the network.
const Icon = ({ children }) => (
  <svg className="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {children}
  </svg>
)

export const MicIcon = () => (
  <Icon>
    <rect x="9" y="3" width="6" height="11" rx="3" />
    <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
  </Icon>
)

export const StopIcon = () => (
  <Icon>
    <rect x="7" y="7" width="10" height="10" rx="2" fill="currentColor" />
  </Icon>
)

export const VideoIcon = () => (
  <Icon>
    <rect x="3" y="6" width="13" height="12" rx="3" />
    <path d="m16 11 5-3v8l-5-3" />
  </Icon>
)

export const SpeakerIcon = () => (
  <Icon>
    <path d="M4 9v6h4l5 4V5L8 9zM17 9a4 4 0 0 1 0 6" />
  </Icon>
)
