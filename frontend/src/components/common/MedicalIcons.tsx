import { SvgIcon, SvgIconProps } from '@mui/material'

function BaseIcon({ children, ...props }: SvgIconProps) {
  const isDecorative = !props['aria-label'] && !props.titleAccess
  return (
    <SvgIcon
      viewBox="0 0 24 24"
      aria-hidden={isDecorative ? true : undefined}
      focusable="false"
      {...props}
    >
      {children}
    </SvgIcon>
  )
}

export function IconStethoscope(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M4.5 3v5a4.5 4.5 0 0 0 9 0V3m-9 0h2m7 0h2m-5 9.5A4.5 4.5 0 0 1 18 17v1.5a2.5 2.5 0 0 1-5 0V17"
      />
      <circle cx="18" cy="10" r="2" fill="currentColor" />
    </BaseIcon>
  )
}

export function IconHospital(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M3 21h18M5 21V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16M9 9h6m-3-3v6m-3 6h2m2 0h2"
      />
    </BaseIcon>
  )
}

export function IconActivity(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M22 12h-4l-3 9L9 3l-3 9H2"
      />
    </BaseIcon>
  )
}

export function IconFlask(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M10 2v5.5L4.4 18.2A2 2 0 0 0 6.1 21h11.8a2 2 0 0 0 1.7-2.8L14 7.5V2m-5 0h6m-8 12h10"
      />
    </BaseIcon>
  )
}

export function IconRadiology(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M12 2v20m-7-3 14-14m-14 0 14 14M4.9 8.2a9 9 0 0 1 14.2 0M4.9 15.8a9 9 0 0 0 14.2 0"
      />
    </BaseIcon>
  )
}

export function IconPill(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="m10.5 20.5 10-10a4.95 4.95 0 1 0-7-7l-10 10a4.95 4.95 0 1 0 7 7Zm-2-5 7-7"
      />
    </BaseIcon>
  )
}

export function IconBed(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M2 4v16M2 8h18a2 2 0 0 1 2 2v10M2 17h20M6 8v4"
      />
    </BaseIcon>
  )
}

export function IconReceipt(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M4 2v20l3-2 3 2 3-2 3 2 4-2V2l-4 2-3-2-3 2-3-2-3 2-3-2Zm4 6h8m-8 4h8m-8 4h5"
      />
    </BaseIcon>
  )
}

export function IconShield(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"
      />
    </BaseIcon>
  )
}

export function IconBrain(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z"
      />
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z"
      />
    </BaseIcon>
  )
}

export function IconUser(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"
      />
      <circle cx="12" cy="7" r="4" fill="none" stroke="currentColor" strokeWidth="2" />
    </BaseIcon>
  )
}

export function IconSettings(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <circle cx="12" cy="12" r="3" fill="none" stroke="currentColor" strokeWidth="2" />
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"
      />
    </BaseIcon>
  )
}

export function IconSparkles(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="currentColor"
        d="m12 3 1.9 5.8a2 2 0 0 0 1.3 1.3L21 12l-5.8 1.9a2 2 0 0 0-1.3 1.3L12 21l-1.9-5.8a2 2 0 0 0-1.3-1.3L3 12l5.8-1.9a2 2 0 0 0 1.3-1.3L12 3Z"
      />
    </BaseIcon>
  )
}

export function IconArrowRight(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M5 12h14m-7-7 7 7-7 7"
      />
    </BaseIcon>
  )
}

export function IconChevronLeft(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="m15 18-6-6 6-6"
      />
    </BaseIcon>
  )
}

export function IconChevronRight(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="m9 18 6-6-6-6"
      />
    </BaseIcon>
  )
}

export function IconPause(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <rect x="6" y="4" width="4" height="16" rx="1" fill="currentColor" />
      <rect x="14" y="4" width="4" height="16" rx="1" fill="currentColor" />
    </BaseIcon>
  )
}

export function IconPlay(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path d="m7 4 12 8-12 8V4z" fill="currentColor" />
    </BaseIcon>
  )
}

export function IconCheck(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M20 6 9 17l-5-5"
      />
    </BaseIcon>
  )
}

export function IconMenu(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M3 12h18M3 6h18M3 18h18"
      />
    </BaseIcon>
  )
}

export function IconClose(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M18 6 6 18M6 6l12 12"
      />
    </BaseIcon>
  )
}

export function IconClock(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" strokeWidth="2" />
      <polyline points="12 6 12 12 16 14" fill="none" stroke="currentColor" strokeWidth="2" />
    </BaseIcon>
  )
}

export function IconPhone(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"
      />
    </BaseIcon>
  )
}

export function IconMapPin(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"
      />
      <circle cx="12" cy="10" r="3" fill="none" stroke="currentColor" strokeWidth="2" />
    </BaseIcon>
  )
}

export function IconMail(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <rect x="2" y="4" width="20" height="16" rx="2" fill="none" stroke="currentColor" strokeWidth="2" />
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"
      />
    </BaseIcon>
  )
}

export function IconBell(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9M10.3 21a1.94 1.94 0 0 0 3.4 0"
      />
    </BaseIcon>
  )
}

export function IconBellOff(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M8.7 3A6 6 0 0 1 18 8a21.3 21.3 0 0 0 .6 5M17 17H3s3-2 3-9a4.67 4.67 0 0 1 .3-1.7M10.3 21a1.94 1.94 0 0 0 3.4 0M2 2l20 20"
      />
    </BaseIcon>
  )
}

export function IconSearch(props: SvgIconProps) {
  return (
    <BaseIcon {...props}>
      <circle cx="11" cy="11" r="8" fill="none" stroke="currentColor" strokeWidth="2" />
      <line x1="21" y1="21" x2="16.65" y2="16.65" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </BaseIcon>
  )
}
