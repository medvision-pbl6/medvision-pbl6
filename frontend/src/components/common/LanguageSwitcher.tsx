import { Button, Menu, MenuItem } from '@mui/material'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'

export const LanguageSwitcher = () => {
  const { i18n } = useTranslation()
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null)
  const isEn = i18n.language.startsWith('en')
  const open = Boolean(anchorEl)

  const handleClick = (event: React.MouseEvent<HTMLButtonElement>) => {
    setAnchorEl(event.currentTarget)
  }

  const handleClose = () => {
    setAnchorEl(null)
  }

  const changeLanguage = (lng: string) => {
    void i18n.changeLanguage(lng)
    handleClose()
  }

  return (
    <>
      <Button
        color="inherit"
        variant="outlined"
        size="small"
        onClick={handleClick}
        aria-label={isEn ? 'Change interface language (English)' : 'Đổi ngôn ngữ hiển thị (Tiếng Việt)'}
        aria-haspopup="menu"
        aria-expanded={open ? 'true' : undefined}
        sx={{
          minWidth: 48,
          minHeight: 44,
          px: 1.5,
          borderRadius: 2.5,
          fontWeight: 700,
          borderColor: 'divider',
          color: 'text.primary',
        }}
      >
        {isEn ? 'EN' : 'VI'}
      </Button>
      <Menu
        anchorEl={anchorEl}
        open={open}
        onClose={handleClose}
      >
        <MenuItem
          onClick={() => changeLanguage('vi')}
          selected={!isEn}
        >
          Tiếng Việt (VI)
        </MenuItem>
        <MenuItem
          onClick={() => changeLanguage('en')}
          selected={isEn}
        >
          English (EN)
        </MenuItem>
      </Menu>
    </>
  )
}
