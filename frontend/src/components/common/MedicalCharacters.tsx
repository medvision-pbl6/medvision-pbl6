import { Box, BoxProps } from '@mui/material'
import { motion, useReducedMotion } from 'framer-motion'

/**
 * Animated SVG Medical Characters & Clinical Illustrations
 * Crafted for MedVision Premium Light Healthcare UI
 */

interface CharacterProps extends BoxProps {
  size?: number
  animate?: boolean
}

/**
 * Friendly Doctor Character (Bác sĩ nam áo blouse trắng & ống nghe)
 * Features lively waving arm and breathing motion
 */
export function DoctorCharacter({ size = 260, animate = true, sx, ...props }: CharacterProps) {
  const reducedMotion = useReducedMotion()
  const shouldAnimate = animate && !reducedMotion
  return (
    <Box
      aria-hidden="true"
      sx={{
        width: size,
        height: size * 1.15,
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        position: 'relative',
        ...sx,
      }}
      {...props}
    >
      <motion.svg
        viewBox="0 0 200 230"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{ width: '100%', height: '100%', overflow: 'visible' }}
        animate={shouldAnimate ? { y: [0, -6, 0] } : undefined}
        transition={{ duration: 3.6, repeat: Infinity, ease: 'easeInOut' }}
      >
        {/* Soft Background Aura / Glow */}
        <circle cx="100" cy="115" r="90" fill="url(#doc_glow)" opacity="0.65" />

        {/* Shadow */}
        <ellipse cx="100" cy="218" rx="55" ry="7" fill="#123B5D" opacity="0.12" />

        {/* Body / Torso */}
        {/* Inner Shirt (Medical Blue) */}
        <path d="M72 135 L100 155 L128 135 L124 212 L76 212 Z" fill="#2478CF" />

        {/* Tie / Collar */}
        <path d="M96 130 L100 148 L104 130 Z" fill="#15B8C8" />
        <path d="M98 148 L102 148 L103 175 L100 180 L97 175 Z" fill="#123B5D" />

        {/* Lab Coat (White with subtle soft shadows) */}
        <path
          d="M60 135 C65 125 78 120 100 120 C122 120 135 125 140 135 L145 215 C145 217 143 218 141 218 L124 218 L128 142 L100 162 L72 142 L76 218 L59 218 C57 218 55 217 55 215 Z"
          fill="#FFFFFF"
          stroke="#E2EAF1"
          strokeWidth="1.5"
        />
        {/* Lab Coat Lapels */}
        <path d="M72 120 L88 155 L74 150 Z" fill="#F0F7FD" stroke="#CBDCEB" strokeWidth="1" />
        <path d="M128 120 L112 155 L126 150 Z" fill="#F0F7FD" stroke="#CBDCEB" strokeWidth="1" />

        {/* Pocket & Pen */}
        <rect x="68" y="165" width="16" height="18" rx="2" fill="#F8FBFF" stroke="#CBDCEB" strokeWidth="1" />
        <line x1="72" y1="161" x2="72" y2="167" stroke="#2478CF" strokeWidth="2" strokeLinecap="round" />
        <line x1="76" y1="163" x2="76" y2="167" stroke="#15B8C8" strokeWidth="1.5" strokeLinecap="round" />

        {/* Stethoscope */}
        <path
          d="M80 130 C80 155 86 175 100 175 C114 175 120 155 120 130"
          stroke="#4B637B"
          strokeWidth="3.5"
          strokeLinecap="round"
          fill="none"
        />
        <path d="M100 175 L100 188" stroke="#4B637B" strokeWidth="3" strokeLinecap="round" fill="none" />
        <circle cx="100" cy="192" r="6" fill="#15B8C8" stroke="#FFFFFF" strokeWidth="1.5" />
        <circle cx="79" cy="128" r="3" fill="#123B5D" />
        <circle cx="121" cy="128" r="3" fill="#123B5D" />

        {/* Neck */}
        <rect x="88" y="105" width="24" height="22" rx="4" fill="#FCD5B5" />

        {/* Head */}
        <ellipse cx="100" cy="85" rx="26" ry="29" fill="#FDE2CD" />

        {/* Hair */}
        <path
          d="M74 80 C73 62 84 52 100 52 C116 52 127 62 126 80 C124 74 120 70 114 69 C106 68 102 72 95 68 C88 65 80 72 74 80 Z"
          fill="#1E293B"
        />
        {/* Sideburns */}
        <path d="M74 80 L74 92 L78 88 Z" fill="#1E293B" />
        <path d="M126 80 L126 92 L122 88 Z" fill="#1E293B" />

        {/* Face Details */}
        {/* Eyebrows */}
        <path d="M84 75 Q90 73 94 76" stroke="#334155" strokeWidth="2" strokeLinecap="round" fill="none" />
        <path d="M106 76 Q110 73 116 75" stroke="#334155" strokeWidth="2" strokeLinecap="round" fill="none" />

        {/* Eyes (Friendly, caring) */}
        <circle cx="89" cy="83" r="2.8" fill="#0F172A" />
        <circle cx="90" cy="82" r="1" fill="#FFFFFF" />
        <circle cx="111" cy="83" r="2.8" fill="#0F172A" />
        <circle cx="112" cy="82" r="1" fill="#FFFFFF" />

        {/* Nose */}
        <path d="M100 83 L98 92 L102 92" stroke="#E0A985" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" fill="none" />

        {/* Gentle Smile */}
        <path d="M92 98 Q100 105 108 98" stroke="#DC2626" strokeWidth="1.8" strokeLinecap="round" fill="none" />

        {/* Ears */}
        <ellipse cx="73" cy="87" rx="4" ry="6" fill="#FCD5B5" />
        <ellipse cx="127" cy="87" rx="4" ry="6" fill="#FCD5B5" />

        {/* Left Arm holding Digital Tablet with ECG pulse */}
        <motion.g
          animate={animate ? { rotate: [0, 2, 0] } : undefined}
          transition={{ duration: 3.2, repeat: Infinity, ease: 'easeInOut' }}
          style={{ transformOrigin: '55px 135px' }}
        >
          <path d="M60 135 L42 175 L52 182 L68 145 Z" fill="#FFFFFF" stroke="#E2EAF1" strokeWidth="1" />
          {/* Hand */}
          <circle cx="39" cy="180" r="7" fill="#FCD5B5" />
          {/* Digital Tablet */}
          <rect x="22" y="160" width="26" height="36" rx="3" fill="#123B5D" stroke="#38BDF8" strokeWidth="1" />
          <rect x="25" y="164" width="20" height="26" rx="2" fill="#0E2439" />
          {/* ECG Line on tablet */}
          <path d="M26 177 L30 177 L32 171 L34 182 L36 175 L38 177 L43 177" stroke="#15B8C8" strokeWidth="1.2" fill="none" />
          <circle cx="35" cy="193" r="1.5" fill="#56CFAE" />
        </motion.g>

        {/* Right Arm — Lively Waving Hand */}
        <motion.g
          animate={animate ? { rotate: [0, 12, -6, 12, 0] } : undefined}
          transition={{ duration: 2.8, repeat: Infinity, ease: 'easeInOut', delay: 0.2 }}
          style={{ transformOrigin: '140px 135px' }}
        >
          <path d="M140 135 L160 162 L150 168 L134 142 Z" fill="#FFFFFF" stroke="#E2EAF1" strokeWidth="1" />
          {/* Forearm & Hand pointing/waving */}
          <path d="M158 162 L172 145 L164 140 L152 165 Z" fill="#FFFFFF" />
          <circle cx="170" cy="142" r="7" fill="#FCD5B5" />
        </motion.g>

        {/* Medical Cross Badge on Doctor's Coat */}
        <rect x="122" y="162" width="14" height="14" rx="3" fill="#E7F5FF" />
        <path d="M129 165 L129 173 M125 169 L133 169" stroke="#2478CF" strokeWidth="2" strokeLinecap="round" />

        {/* Gradient Definitions */}
        <defs>
          <radialGradient id="doc_glow" cx="0.5" cy="0.5" r="0.5" fx="0.5" fy="0.5">
            <stop offset="0%" stopColor="#2478CF" stopOpacity="0.18" />
            <stop offset="60%" stopColor="#15B8C8" stopOpacity="0.06" />
            <stop offset="100%" stopColor="#F8FBFF" stopOpacity="0" />
          </radialGradient>
        </defs>
      </motion.svg>
    </Box>
  )
}

/**
 * Friendly Nurse Character (Điều dưỡng nữ trang phục Teal & bảng kẹp hồ sơ)
 * Features warm sway and greeting motion
 */
export function NurseCharacter({ size = 260, animate = true, sx, ...props }: CharacterProps) {
  const reducedMotion = useReducedMotion()
  const shouldAnimate = animate && !reducedMotion
  return (
    <Box
      aria-hidden="true"
      sx={{
        width: size,
        height: size * 1.15,
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        position: 'relative',
        ...sx,
      }}
      {...props}
    >
      <motion.svg
        viewBox="0 0 200 230"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{ width: '100%', height: '100%', overflow: 'visible' }}
        animate={shouldAnimate ? { y: [0, -5, 0] } : undefined}
        transition={{ duration: 3.4, repeat: Infinity, ease: 'easeInOut', delay: 0.2 }}
      >
        {/* Soft Background Aura / Glow */}
        <circle cx="100" cy="115" r="90" fill="url(#nurse_glow)" opacity="0.65" />

        {/* Shadow */}
        <ellipse cx="100" cy="218" rx="55" ry="7" fill="#123B5D" opacity="0.12" />

        {/* Torso / Scrubs (Healthcare Teal #15B8C8) */}
        <path
          d="M62 135 C68 126 80 122 100 122 C120 122 132 126 138 135 L144 215 C144 217 142 218 140 218 L60 218 C58 218 56 217 56 215 Z"
          fill="#15B8C8"
        />

        {/* V-Neck Collar */}
        <path d="M84 122 L100 148 L116 122 Z" fill="#0D9488" />
        <path d="M92 122 L100 136 L108 122 Z" fill="#FDE2CD" />

        {/* Hospital Staff Badge Lanyard */}
        <path d="M88 122 L96 160 M112 122 L104 160" stroke="#2478CF" strokeWidth="1.5" strokeDasharray="3 2" fill="none" />
        <rect x="94" y="160" width="12" height="16" rx="2" fill="#FFFFFF" stroke="#CBDCEB" strokeWidth="1" />
        <rect x="96" y="163" width="8" height="6" fill="#38BDF8" />
        <line x1="96" y1="172" x2="104" y2="172" stroke="#94A3B8" strokeWidth="1" />

        {/* Neck */}
        <rect x="90" y="105" width="20" height="20" rx="4" fill="#FCD5B5" />

        {/* Head */}
        <ellipse cx="100" cy="85" rx="24" ry="27" fill="#FDE2CD" />

        {/* Hair (Tied up medical bun with soft bangs) */}
        <circle cx="100" cy="52" r="16" fill="#451A03" />
        <path
          d="M75 82 C74 65 84 56 100 56 C116 56 126 65 125 82 C122 74 115 70 108 70 C100 70 98 74 90 71 C84 68 78 74 75 82 Z"
          fill="#451A03"
        />
        {/* Hair bun clip / ribbon */}
        <rect x="94" y="58" width="12" height="4" rx="2" fill="#15B8C8" />

        {/* Face Details */}
        {/* Eyebrows */}
        <path d="M85 76 Q90 74 94 76" stroke="#451A03" strokeWidth="1.8" strokeLinecap="round" fill="none" />
        <path d="M106 76 Q110 74 115 76" stroke="#451A03" strokeWidth="1.8" strokeLinecap="round" fill="none" />

        {/* Eyes (Smiling eyes) */}
        <circle cx="90" cy="82" r="2.6" fill="#0F172A" />
        <circle cx="91" cy="81" r="1" fill="#FFFFFF" />
        <circle cx="110" cy="82" r="2.6" fill="#0F172A" />
        <circle cx="111" cy="81" r="1" fill="#FFFFFF" />

        {/* Cheeks Blush */}
        <ellipse cx="84" cy="88" rx="4" ry="2.5" fill="#FDA4AF" opacity="0.6" />
        <ellipse cx="116" cy="88" rx="4" ry="2.5" fill="#FDA4AF" opacity="0.6" />

        {/* Nose */}
        <circle cx="100" cy="88" r="1.5" fill="#E0A985" />

        {/* Sweet Smile */}
        <path d="M94 94 Q100 101 106 94" stroke="#E11D48" strokeWidth="1.8" strokeLinecap="round" fill="none" />

        {/* Ears */}
        <ellipse cx="75" cy="86" rx="3.5" ry="5.5" fill="#FCD5B5" />
        <ellipse cx="125" cy="86" rx="3.5" ry="5.5" fill="#FCD5B5" />

        {/* Right Arm Holding Clipboard with subtle sway */}
        <motion.g
          animate={animate ? { rotate: [0, 3, 0] } : undefined}
          transition={{ duration: 3, repeat: Infinity, ease: 'easeInOut' }}
          style={{ transformOrigin: '135px 135px' }}
        >
          <path d="M135 135 L150 170 L140 175 L126 142 Z" fill="#15B8C8" />
          {/* Hand */}
          <circle cx="145" cy="178" r="6.5" fill="#FCD5B5" />
          {/* Medical Clipboard */}
          <rect x="135" y="160" width="30" height="42" rx="3" fill="#F8FAFC" stroke="#CBD5E1" strokeWidth="1.5" />
          <rect x="144" y="156" width="12" height="6" rx="1.5" fill="#94A3B8" />
          {/* Checklist rows on paper */}
          <line x1="141" y1="170" x2="149" y2="170" stroke="#15B8C8" strokeWidth="1.5" strokeLinecap="round" />
          <line x1="152" y1="170" x2="160" y2="170" stroke="#CBD5E1" strokeWidth="1.5" strokeLinecap="round" />
          <line x1="141" y1="176" x2="149" y2="176" stroke="#10B981" strokeWidth="1.5" strokeLinecap="round" />
          <line x1="152" y1="176" x2="158" y2="176" stroke="#CBD5E1" strokeWidth="1.5" strokeLinecap="round" />
          <line x1="141" y1="182" x2="149" y2="182" stroke="#2478CF" strokeWidth="1.5" strokeLinecap="round" />
          <line x1="152" y1="182" x2="161" y2="182" stroke="#CBD5E1" strokeWidth="1.5" strokeLinecap="round" />
        </motion.g>

        {/* Left Arm — Welcoming gesture */}
        <motion.g
          animate={animate ? { rotate: [0, -6, 0] } : undefined}
          transition={{ duration: 3.2, repeat: Infinity, ease: 'easeInOut', delay: 0.4 }}
          style={{ transformOrigin: '64px 135px' }}
        >
          <path d="M64 135 L48 170 L58 175 L72 142 Z" fill="#15B8C8" />
          <circle cx="48" cy="174" r="6.5" fill="#FCD5B5" />
        </motion.g>

        {/* Gradient Definitions */}
        <defs>
          <radialGradient id="nurse_glow" cx="0.5" cy="0.5" r="0.5" fx="0.5" fy="0.5">
            <stop offset="0%" stopColor="#15B8C8" stopOpacity="0.20" />
            <stop offset="60%" stopColor="#56CFAE" stopOpacity="0.08" />
            <stop offset="100%" stopColor="#F8FBFF" stopOpacity="0" />
          </radialGradient>
        </defs>
      </motion.svg>
    </Box>
  )
}

/**
 * Receptionist Guiding Character (Nhân viên tiếp đón hướng dẫn quét mã QR)
 * Features arm pointing gracefully towards the QR code card
 */
export function ReceptionistGuidingCharacter({ size = 240, animate = true, sx, ...props }: CharacterProps) {
  const reducedMotion = useReducedMotion()
  const shouldAnimate = animate && !reducedMotion
  return (
    <Box
      aria-hidden="true"
      sx={{
        width: size,
        height: size * 1.15,
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        position: 'relative',
        ...sx,
      }}
      {...props}
    >
      <motion.svg
        viewBox="0 0 200 230"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{ width: '100%', height: '100%', overflow: 'visible' }}
        animate={shouldAnimate ? { y: [0, -5, 0] } : undefined}
        transition={{ duration: 3.5, repeat: Infinity, ease: 'easeInOut' }}
      >
        {/* Soft Background Aura */}
        <circle cx="100" cy="115" r="88" fill="url(#rec_glow)" opacity="0.6" />
        <ellipse cx="100" cy="218" rx="52" ry="7" fill="#123B5D" opacity="0.1" />

        {/* Uniform Dress (Healthcare Soft Sky Blue #2478CF) */}
        <path
          d="M64 135 C70 126 80 122 100 122 C120 122 130 126 136 135 L142 215 C142 217 140 218 138 218 L62 218 C60 218 58 217 58 215 Z"
          fill="#2478CF"
        />
        {/* White Collar Shirt */}
        <path d="M86 122 L100 144 L114 122 Z" fill="#FFFFFF" />
        <path d="M94 122 L100 132 L106 122 Z" fill="#FDE2CD" />
        {/* Tie Ribbon */}
        <path d="M96 132 L104 132 L102 152 L98 152 Z" fill="#15B8C8" />

        {/* Headset for Receptionist */}
        <path d="M72 82 C72 66 84 54 100 54 C116 54 128 66 128 82" stroke="#475569" strokeWidth="2.5" fill="none" strokeLinecap="round" />
        <circle cx="72" cy="84" r="5" fill="#123B5D" />
        <path d="M72 84 L84 98" stroke="#475569" strokeWidth="2" strokeLinecap="round" fill="none" />
        <circle cx="85" cy="99" r="3" fill="#15B8C8" />

        {/* Neck */}
        <rect x="90" y="105" width="20" height="20" rx="4" fill="#FCD5B5" />

        {/* Head */}
        <ellipse cx="100" cy="85" rx="24" ry="27" fill="#FDE2CD" />

        {/* Hair */}
        <path
          d="M74 84 C73 66 82 56 100 56 C118 56 127 66 126 84 C123 74 116 70 108 70 C100 70 98 74 90 71 C84 68 78 74 74 84 Z"
          fill="#1E293B"
        />

        {/* Friendly Face */}
        <circle cx="90" cy="82" r="2.6" fill="#0F172A" />
        <circle cx="91" cy="81" r="1" fill="#FFFFFF" />
        <circle cx="110" cy="82" r="2.6" fill="#0F172A" />
        <circle cx="111" cy="81" r="1" fill="#FFFFFF" />
        <ellipse cx="84" cy="88" rx="4" ry="2.5" fill="#FDA4AF" opacity="0.6" />
        <ellipse cx="116" cy="88" rx="4" ry="2.5" fill="#FDA4AF" opacity="0.6" />
        <path d="M94 94 Q100 101 106 94" stroke="#E11D48" strokeWidth="1.8" strokeLinecap="round" fill="none" />

        {/* Left Arm Resting Politely */}
        <path d="M64 135 L52 170 L60 175 L72 142 Z" fill="#2478CF" />
        <circle cx="52" cy="174" r="6" fill="#FCD5B5" />

        {/* Right Arm — Pointing Gracefully to the QR Code with Animated Pulse */}
        <motion.g
          animate={animate ? { rotate: [0, -8, 2, -8, 0], x: [0, 4, 0] } : undefined}
          transition={{ duration: 2.6, repeat: Infinity, ease: 'easeInOut' }}
          style={{ transformOrigin: '136px 135px' }}
        >
          <path d="M136 135 L168 152 L164 160 L128 144 Z" fill="#2478CF" />
          {/* Extended Hand Pointing Index Finger */}
          <ellipse cx="174" cy="154" rx="7" ry="5" fill="#FCD5B5" />
          <path d="M176 153 L190 151" stroke="#FCD5B5" strokeWidth="3" strokeLinecap="round" />
          {/* Guiding Sparkle at finger tip */}
          <motion.circle
            cx="195"
            cy="151"
            r="3"
            fill="#38BDF8"
            animate={{ scale: [1, 1.8, 1], opacity: [0.5, 1, 0.5] }}
            transition={{ duration: 1.5, repeat: Infinity }}
          />
        </motion.g>

        {/* Staff ID Badge */}
        <rect x="94" y="160" width="12" height="15" rx="2" fill="#FFFFFF" stroke="#CBDCEB" strokeWidth="1" />
        <rect x="96" y="162" width="8" height="5" fill="#2478CF" />

        {/* Definitions */}
        <defs>
          <radialGradient id="rec_glow" cx="0.5" cy="0.5" r="0.5" fx="0.5" fy="0.5">
            <stop offset="0%" stopColor="#2478CF" stopOpacity="0.22" />
            <stop offset="70%" stopColor="#E7F5FF" stopOpacity="0.05" />
            <stop offset="100%" stopColor="#F8FBFF" stopOpacity="0" />
          </radialGradient>
        </defs>
      </motion.svg>
    </Box>
  )
}

/**
 * Animated High-Tech AI Diagnostics Scanner Scene
 */
export function AiScannerIllustration({ size = 320, animate = true, sx, ...props }: CharacterProps) {
  const reducedMotion = useReducedMotion()
  const shouldAnimate = animate && !reducedMotion
  return (
    <Box
      aria-hidden="true"
      sx={{
        width: size,
        height: size * 0.85,
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        position: 'relative',
        ...sx,
      }}
      {...props}
    >
      <motion.svg
        viewBox="0 0 320 260"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        style={{ width: '100%', height: '100%', overflow: 'visible' }}
      >
        {/* Base Platform */}
        <ellipse cx="160" cy="235" rx="120" ry="16" fill="#E2EAF1" />
        <ellipse cx="160" cy="232" rx="100" ry="12" fill="#F0F7FD" stroke="#CBDCEB" strokeWidth="1" />

        {/* CT/MRI Scanner Gantry Ring */}
        <ellipse cx="160" cy="130" rx="90" ry="90" fill="#FFFFFF" stroke="#E2EAF1" strokeWidth="12" />
        <ellipse cx="160" cy="130" rx="72" ry="72" fill="#F8FBFF" stroke="#38BDF8" strokeWidth="2" strokeDasharray="6 4" />
        <ellipse cx="160" cy="130" rx="55" ry="55" fill="#0E2439" />

        {/* Chest Silhouette Inside Scanner */}
        <path
          d="M142 120 C140 108 148 100 160 100 C172 100 180 108 178 120 C182 128 184 140 178 152 C172 160 165 162 160 162 C155 162 148 160 142 152 C136 140 138 128 142 120 Z"
          fill="#1E293B"
          stroke="#38BDF8"
          strokeWidth="1.5"
          opacity="0.85"
        />

        {/* Ribcage / Lung Field Highlights */}
        <path d="M148 124 C152 122 156 126 156 134 C156 142 152 148 148 146" stroke="#38BDF8" strokeWidth="1.5" fill="none" opacity="0.7" />
        <path d="M172 124 C168 122 164 126 164 134 C164 142 168 148 172 146" stroke="#38BDF8" strokeWidth="1.5" fill="none" opacity="0.7" />

        {/* AI Grad-CAM Heatmap Pulse on Left Lung */}
        {shouldAnimate && (
          <motion.circle
            cx="150"
            cy="135"
            r="12"
            fill="url(#cam_heat)"
            animate={{ scale: [1, 1.4, 1], opacity: [0.6, 0.9, 0.6] }}
            transition={{ duration: 2.2, repeat: Infinity, ease: 'easeInOut' }}
          />
        )}

        {/* Scanning Laser Beam traversing up and down */}
        {shouldAnimate && (
          <motion.line
            x1="108"
            y1="100"
            x2="212"
            y2="100"
            stroke="#22D3EE"
            strokeWidth="2.5"
            strokeLinecap="round"
            filter="url(#laser_blur)"
            animate={{ y1: [100, 160, 100], y2: [100, 160, 100] }}
            transition={{ duration: 3, repeat: Infinity, ease: 'easeInOut' }}
          />
        )}

        {/* AI DenseNet121 Floating Metric Badges */}
        <g transform="translate(18, 50)">
          <rect width="90" height="36" rx="8" fill="#FFFFFF" stroke="#E2EAF1" strokeWidth="1" filter="url(#drop_card)" />
          <circle cx="16" cy="18" r="6" fill="#D1FAE5" />
          <path d="M13 18 L15 20 L19 16" stroke="#059669" strokeWidth="1.5" strokeLinecap="round" />
          <text x="30" y="16" fill="#64748B" fontSize="9" fontWeight="600">Độ nhạy AI</text>
          <text x="30" y="28" fill="#0E2439" fontSize="12" fontWeight="800">98.5%</text>
        </g>

        <g transform="translate(215, 60)">
          <rect width="90" height="36" rx="8" fill="#FFFFFF" stroke="#E2EAF1" strokeWidth="1" filter="url(#drop_card)" />
          <circle cx="16" cy="18" r="6" fill="#E0F2FE" />
          <path d="M16 14 L16 18 L19 18" stroke="#0284C7" strokeWidth="1.5" strokeLinecap="round" />
          <text x="30" y="16" fill="#64748B" fontSize="9" fontWeight="600">Thời gian xử lý</text>
          <text x="30" y="28" fill="#0E2439" fontSize="12" fontWeight="800">3.2 Giây</text>
        </g>

        <g transform="translate(30, 175)">
          <rect width="98" height="36" rx="8" fill="#FFFFFF" stroke="#E2EAF1" strokeWidth="1" filter="url(#drop_card)" />
          <circle cx="16" cy="18" r="6" fill="#FEF3C7" />
          <path d="M16 14 L16 19 M16 22 L16 22.5" stroke="#D97706" strokeWidth="1.8" strokeLinecap="round" />
          <text x="30" y="16" fill="#64748B" fontSize="9" fontWeight="600">Phát hiện bệnh</text>
          <text x="30" y="28" fill="#0E2439" fontSize="11" fontWeight="800">14 Bất thường</text>
        </g>

        {/* Definitions */}
        <defs>
          <radialGradient id="cam_heat" cx="0.5" cy="0.5" r="0.5" fx="0.5" fy="0.5">
            <stop offset="0%" stopColor="#EF4444" stopOpacity="0.85" />
            <stop offset="50%" stopColor="#F59E0B" stopOpacity="0.5" />
            <stop offset="100%" stopColor="#38BDF8" stopOpacity="0" />
          </radialGradient>
          <filter id="laser_blur" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="2" />
          </filter>
          <filter id="drop_card" x="-10%" y="-10%" width="120%" height="130%">
            <feDropShadow dx="0" dy="4" stdDeviation="6" floodColor="#123B5D" floodOpacity="0.08" />
          </filter>
        </defs>
      </motion.svg>
    </Box>
  )
}
