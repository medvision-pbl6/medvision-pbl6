import React from 'react'
import { Box, BoxProps, Typography } from '@mui/material'
import { MEDVISION_COLORS } from '../../app/theme/theme'

/**
 * Calm ambient atmospheric backdrop for medical surfaces (decorative, aria-hidden)
 */
export function AmbientOrbs({
  mode = 'light',
  sx,
  ...props
}: BoxProps & { mode?: 'light' | 'dark' }) {
  const isDark = mode === 'dark'
  return (
    <Box
      aria-hidden="true"
      sx={{
        position: 'absolute',
        inset: 0,
        overflow: 'hidden',
        pointerEvents: 'none',
        zIndex: 0,
        ...sx,
      }}
      {...props}
    >
      <Box
        sx={{
          position: 'absolute',
          top: '-8%',
          right: '-5%',
          width: { xs: 280, md: 560 },
          height: { xs: 280, md: 560 },
          borderRadius: '50%',
          background: isDark
            ? 'radial-gradient(circle, rgba(2, 132, 199, 0.24) 0%, rgba(14, 116, 144, 0.08) 50%, rgba(15, 23, 42, 0) 70%)'
            : 'radial-gradient(circle, rgba(27, 110, 194, 0.12) 0%, rgba(14, 116, 144, 0.06) 50%, rgba(242, 247, 251, 0) 70%)',
          filter: isDark ? 'blur(72px)' : 'blur(52px)',
          animation: 'mv-ambient-drift 26s ease-in-out infinite',
        }}
      />

      <Box
        sx={{
          position: 'absolute',
          bottom: '5%',
          left: '-8%',
          width: { xs: 260, md: 500 },
          height: { xs: 260, md: 500 },
          borderRadius: '50%',
          background: isDark
            ? 'radial-gradient(circle, rgba(5, 150, 105, 0.18) 0%, rgba(14, 116, 144, 0.06) 50%, rgba(15, 23, 42, 0) 70%)'
            : 'radial-gradient(circle, rgba(5, 150, 105, 0.09) 0%, rgba(27, 110, 194, 0.04) 50%, rgba(242, 247, 251, 0) 70%)',
          filter: isDark ? 'blur(76px)' : 'blur(48px)',
          animation: 'mv-ambient-drift-rev 30s ease-in-out infinite',
        }}
      />
    </Box>
  )
}

/**
 * Decorative ECG Wave Accent Line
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
      aria-hidden="true"
      sx={{
        width: '100%',
        maxWidth: 320,
        height,
        display: 'flex',
        alignItems: 'center',
        overflow: 'hidden',
        pointerEvents: 'none',
        opacity: 0.9,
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
 * Clinical Floating Badge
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
        px: 2,
        py: 1.25,
        borderRadius: 3,
        background: dark ? 'rgba(15, 37, 55, 0.9)' : 'rgba(255, 255, 255, 0.96)',
        backdropFilter: 'blur(12px)',
        border: dark ? '1px solid rgba(56, 189, 248, 0.25)' : '1px solid rgba(27, 110, 194, 0.16)',
        boxShadow: dark
          ? '0 14px 32px -4px rgba(0, 0, 0, 0.5)'
          : '0 10px 28px -4px rgba(15, 52, 84, 0.14)',
        animation: 'mv-float-slow 6s ease-in-out infinite',
        animationDelay: delay,
        pointerEvents: 'none',
        ...sx,
      }}
    >
      {icon && (
        <Box
          aria-hidden="true"
          sx={{
            width: 38,
            height: 38,
            borderRadius: 2,
            display: 'grid',
            placeItems: 'center',
            bgcolor: MEDVISION_COLORS.blue,
            color: '#FFFFFF',
            flexShrink: 0,
          }}
        >
          {icon}
        </Box>
      )}
      <Box>
        <Typography sx={{ fontWeight: 700, fontSize: '0.875rem', color: dark ? '#FFFFFF' : MEDVISION_COLORS.slateDark, lineHeight: 1.25 }}>
          {title}
        </Typography>
        {subtitle && (
          <Typography variant="caption" sx={{ color: dark ? '#CBD5E1' : MEDVISION_COLORS.slateMuted, fontSize: '0.75rem', fontWeight: 600 }}>
            {subtitle}
          </Typography>
        )}
      </Box>
    </Box>
  )
}

/**
 * Status Pulse Indicator (decorative, aria-hidden)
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
      aria-hidden="true"
      sx={{
        position: 'relative',
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        width: size,
        height: size,
        flexShrink: 0,
      }}
    >
      {ping && (
        <Box
          sx={{
            position: 'absolute',
            width: size * 2.2,
            height: size * 2.2,
            borderRadius: '50%',
            backgroundColor: color,
            animation: 'mv-ping 2s cubic-bezier(0, 0, 0.2, 1) infinite',
          }}
        />
      )}
      <Box
        sx={{
          width: size,
          height: size,
          borderRadius: '50%',
          backgroundColor: color,
        }}
      />
    </Box>
  )
}
