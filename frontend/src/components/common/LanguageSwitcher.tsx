import { Button, Menu, MenuItem } from '@mui/material';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

export const LanguageSwitcher = () => {
  const { i18n } = useTranslation();
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);

  const handleClick = (event: React.MouseEvent<HTMLButtonElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleClose = () => {
    setAnchorEl(null);
  };

  const changeLanguage = (lng: string) => {
    i18n.changeLanguage(lng);
    handleClose();
  };

  return (
    <>
      <Button
        color="inherit"
        onClick={handleClick}
        sx={{ minWidth: 'auto', px: 1, ml: 1 }}
      >
        {i18n.language === 'en' ? 'EN' : 'VI'}
      </Button>
      <Menu
        anchorEl={anchorEl}
        open={Boolean(anchorEl)}
        onClose={handleClose}
      >
        <MenuItem
          onClick={() => changeLanguage('vi')}
          selected={i18n.language === 'vi'}
        >
          Tiếng Việt
        </MenuItem>
        <MenuItem
          onClick={() => changeLanguage('en')}
          selected={i18n.language === 'en'}
        >
          English
        </MenuItem>
      </Menu>
    </>
  );
};
