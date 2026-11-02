import React from 'react'
import { Box, BoxProps, Typography } from '@mui/material'
import { MEDVISION_COLORS } from '../../app/theme/theme'

/**
 * Ambient floating glowing orbs for modern depth and living motion
 */
export function AmbientOrbs({
  mode = 'light',
  sx,
  ...props
}: BoxProps & { mode?: 'light' | 'dark' }) {
  const isDark = mode === 'dark'
  return (
    <Box
      sx={{
        position: 'absolute',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        overflow: 'hidden',
        pointerEvents: 'none',
        zIndex: 0,
        ...sx,
      }}
      {...props}
    >
      {/* Medical Blue Primary Glow Orb */}
      <Box
        sx={{
          position: 'absolute',
          top: '-8%',
          right: '-5%',
          width: { xs: 300, md: 620 },
          height: { xs: 300, md: 620 },
          borderRadius: '50%',
          background: isDark
            ? `radial-gradient(circle, rgba(2, 132, 199, 0.32) 0%, rgba(14, 165, 233, 0.12) 45%, rgba(7, 11, 25, 0) 70%)`
            : `radial-gradient(circle, rgba(21, 184, 200, 0.22) 0%, rgba(36, 120, 207, 0.12) 50%, rgba(235, 243, 250, 0) 70%)`,
          filter: isDark ? 'blur(80px)' : 'blur(55px)',
          animation: 'mv-ambient-drift 22s ease-in-out infinite',
        }}
      />

      {/* Teal / Emerald Secondary Glow Orb */}
      <Box
        sx={{
          position: 'absolute',
          bottom: '5%',
          left: '-8%',
          width: { xs: 280, md: 560 },
          height: { xs: 280, md: 560 },
          borderRadius: '50%',
          background: isDark
            ? `radial-gradient(circle, rgba(13, 148, 136, 0.28) 0%, rgba(16, 185, 129, 0.10) 45%, rgba(7, 11, 25, 0) 70%)`
            : `radial-gradient(circle, rgba(86, 207, 174, 0.18) 0%, rgba(21, 184, 200, 0.08) 50%, rgba(235, 243, 250, 0) 70%)`,
          filter: isDark ? 'blur(85px)' : 'blur(50px)',
          animation: 'mv-ambient-drift-rev 26s ease-in-out infinite',
        }}
      />

      {/* Deep Center Medical Glow Accent */}
      <Box
        sx={{
          position: 'absolute',
          top: '35%',
          left: '25%',
          width: { xs: 220, md: 440 },
          height: { xs: 220, md: 440 },
          borderRadius: '50%',
          background: isDark
            ? `radial-gradient(circle, rgba(56, 189, 248, 0.18) 0%, rgba(2, 132, 199, 0.06) 50%, rgba(7, 11, 25, 0) 70%)`
            : `radial-gradient(circle, rgba(145, 133, 222, 0.09) 0%, rgba(231, 245, 255, 0) 70%)`,
          filter: isDark ? 'blur(75px)' : 'blur(45px)',
          animation: 'mv-ambient-drift 19s ease-in-out infinite',
        }}
      />
    </Box>
  )
}

/**
 * Living Heartbeat / ECG Wave Accent Line
 */
export function StylizedEcgWave({
  color = MEDVISION_COLORS.cyan,
  height = 36,
  strokeWidth = 2,
  sx,
}: {
  color?: string
  height?: number
  strokeWidth?: number
  sx?: BoxProps['sx']
}) {
  return (
    <Box
      sx={{
        width: '100%',
        maxWidth: 320,
        height,
        display: 'flex',
        alignItems: 'center',
        overflow: 'hidden',
        pointerEvents: 'none',
        opacity: 0.95,
        ...sx,
      }}
    >
      <svg
        viewBox="0 0 500 60"
        style={{
          width: '100%',
          height: '100%',
          overflow: 'visible',
        }}
      >
        <path
          d="M 0 30 L 120 30 L 140 10 L 155 50 L 175 5 L 195 55 L 210 25 L 225 35 L 240 30 L 500 30"
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeDasharray="600"
          style={{
            animation: 'mv-ecg-trace 4.5s ease-in-out infinite alternate',
          }}
        />
      </svg>
    </Box>
  )
}

/**
 * Soft Floating Card / Glass Pill that moves gently in 3D-like space
 */
export function FloatingBadge({
  icon,
  title,
  subtitle,
  delay = '0s',
  dark = false,
  sx,
}: {
  icon?: React.ReactNode
  title: string
  subtitle?: string
  delay?: string
  dark?: boolean
  sx?: BoxProps['sx']
}) {
  return (
    <Box
      sx={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 1.5,
        px: 2.25,
        py: 1.25,
        borderRadius: 4,
        background: dark ? 'rgba(15, 23, 42, 0.78)' : 'rgba(255, 255, 255, 0.88)',
        backdropFilter: 'blur(16px)',
        border: dark ? '1px solid rgba(56, 189, 248, 0.28)' : '1px solid rgba(255, 255, 255, 0.95)',
        boxShadow: dark
          ? '0 16px 36px -4px rgba(0, 0, 0, 0.65), 0 0 20px rgba(56, 189, 248, 0.2)'
          : '0 12px 32px -4px rgba(18, 59, 93, 0.12), 0 4px 12px rgba(21, 184, 200, 0.08)',
        animation: 'mv-float-slow 6s ease-in-out infinite',
        animationDelay: delay,
        pointerEvents: 'none',
        ...sx,
      }}
    >
      {icon && (
        <Box
          sx={{
            width: 38,
            height: 38,
            borderRadius: 2.5,
            display: 'grid',
            placeItems: 'center',
            background: `linear-gradient(135deg, ${MEDVISION_COLORS.blue} 0%, ${MEDVISION_COLORS.cyan} 100%)`,
            color: '#FFFFFF',
            boxShadow: '0 4px 14px rgba(36, 120, 207, 0.35)',
            flexShrink: 0,
          }}
        >
          {icon}
        </Box>
      )}
      <Box>
        <Typography sx={{ fontWeight: 750, fontSize: '0.85rem', color: dark ? '#FFFFFF' : MEDVISION_COLORS.slateDark, lineHeight: 1.2 }}>
          {title}
        </Typography>
        {subtitle && (
          <Typography variant="caption" sx={{ color: dark ? '#94A3B8' : MEDVISION_COLORS.slateMuted, fontSize: '0.75rem', fontWeight: 600 }}>
            {subtitle}
          </Typography>
        )}
      </Box>
    </Box>
  )
}

/**
 * Living Status Pulse Indicator (with optional ping effect)
 */
export function PulseDot({
  color = MEDVISION_COLORS.emerald,
  size = 10,
  ping = false,
}: {
  color?: string
  size?: number
  ping?: boolean
}) {
  return (
    <Box
      sx={{
        position: 'relative',
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        width: size,
        height: size,
      }}
    >
      {ping && (
        <Box
          sx={{
            position: 'absolute',
            width: size * 2.4,
            height: size * 2.4,
            borderRadius: '50%',
            backgroundColor: color,
            animation: 'mv-ping 1.8s cubic-bezier(0, 0, 0.2, 1) infinite',
          }}
        />
      )}
      <Box
        sx={{
          position: 'absolute',
          width: size * 2,
          height: size * 2,
          borderRadius: '50%',
          backgroundColor: color,
          opacity: 0.35,
          animation: 'mv-pulse-glow 2.2s infinite ease-in-out',
        }}
      />
      <Box
        sx={{
          width: size,
          height: size,
          borderRadius: '50%',
          backgroundColor: color,
          boxShadow: `0 0 10px ${color}`,
        }}
      />
    </Box>
  )
}
