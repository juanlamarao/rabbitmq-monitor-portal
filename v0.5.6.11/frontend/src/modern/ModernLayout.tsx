import {
  AccountTreeOutlined, AssessmentOutlined, ChevronRight, DashboardOutlined,
  FactCheckOutlined, HomeOutlined, Logout, MenuOpen, NotesOutlined, RuleOutlined, SettingsOutlined,
} from '@mui/icons-material';
import {
  Avatar, Box, Collapse, Drawer, IconButton, List, ListItemButton, ListItemIcon,
  ListItemText, Menu, MenuItem, Stack, Tooltip, Typography, useMediaQuery, useTheme,
} from '@mui/material';
import { useState } from 'react';
import type { ReactNode } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { adminLinks } from '../components/adminNavigation';
import type { PortalSession } from '../services/auth';
import { useAppearance } from '../services/appearance';
import { layout, themeColors } from './theme';
import { themeOptions, useModernAppearance } from './appearance';
import type { ThemePreference } from './appearance';

const operations = [
  { path: '/dashboard', label: 'Dashboard', icon: <DashboardOutlined /> },
  { path: '/clusters', label: 'Clusters', icon: <AccountTreeOutlined /> },
  { path: '/queues', label: 'Filas', icon: <NotesOutlined /> },
  { path: '/audit-logs', label: 'Auditoria', icon: <FactCheckOutlined /> },
];
const management = [
  { path: '/templates', label: 'Templates', icon: <RuleOutlined /> },
  { path: '/bulk-actions', label: 'Edição em massa', icon: <RuleOutlined /> },
  { path: '/reports', label: 'Relatórios', icon: <AssessmentOutlined /> },
];
type NavigationItem = typeof operations[number];

const matches = (path: string, current: string) => path === current ||
  (path !== '/' && path !== '/admin' && current.startsWith(`${path}/`));

export default function ModernLayout({ children, session, onLogout }: {
  children: ReactNode;
  session: PortalSession;
  onLogout: () => void;
}) {
  const { pathname } = useLocation();
  const colors = themeColors(useTheme().palette.mode);
  const { preference, setPreference } = useModernAppearance();
  const workspace = useAppearance().appearance.layout === 'workspace';
  const mobile = useMediaQuery('(max-width:750px)');
  const [compact, setCompact] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [adminOpen, setAdminOpen] = useState<boolean | null>(null);
  const [account, setAccount] = useState<HTMLElement | null>(null);
  const expanded = mobile || !compact;
  const adminRoute = pathname === '/admin' || pathname.startsWith('/admin/');
  const showAdmin = adminOpen ?? adminRoute;
  const width = expanded ? layout.expanded : layout.collapsed;
  const home = { path: '/', label: workspace ? 'Início' : 'Dashboard', icon: workspace ? <HomeOutlined /> : <DashboardOutlined /> };
  const primary = [home, ...operations.filter((item) => workspace || item.path !== '/dashboard')];
  const current = (!workspace && pathname === '/dashboard' ? 'Dashboard'
    : [...primary, ...management, ...adminLinks].find((item) => matches(item.path, pathname))?.label) || 'Portal';
  const displayName = session.name?.trim() || session.email || 'Usuário';
  const initials = displayName.split(/\s+/).slice(0, 2).map((name) => name[0]).join('').toUpperCase();
  const closeNavigation = () => { if (mobile) setMenuOpen(false); };
  const navStyle = {
    minHeight: 36, borderRadius: '6px', mb: .25,
    px: expanded ? 1.25 : .5, justifyContent: expanded ? 'flex-start' : 'center',
    color: 'text.secondary',
    '&:hover': { bgcolor: colors.raised },
    '&.Mui-selected, &.Mui-selected:hover': { color: colors.actionText, bgcolor: colors.selected },
  };
  const iconStyle = { minWidth: expanded ? 28 : 0, color: 'inherit', '& svg': { fontSize: 18 } };

  function navigationItem(item: NavigationItem, indent = false) {
    const active = matches(item.path, pathname) || (!workspace && item.path === '/' && pathname === '/dashboard');
    return <Tooltip key={item.path} title={expanded ? '' : item.label} placement="right">
      <ListItemButton component={Link} to={item.path} selected={active} aria-current={active ? 'page' : undefined}
        aria-label={item.label} onClick={closeNavigation} sx={{ ...navStyle, ...(indent ? { pl: 2.25 } : {}) }}>
        <ListItemIcon sx={iconStyle}>{item.icon}</ListItemIcon>
        {expanded && <ListItemText primary={item.label} primaryTypographyProps={{ noWrap: true, fontSize: 13, fontWeight: active ? 700 : 500 }} />}
      </ListItemButton>
    </Tooltip>;
  }

  return <Box sx={{ display: 'flex', minHeight: '100dvh', width: '100%' }}>
    <Drawer variant={mobile ? 'temporary' : 'permanent'} open={mobile ? menuOpen : undefined}
      onClose={closeNavigation} sx={{ width: mobile ? 0 : width, flexShrink: 0, transition: `width ${layout.motion}ms`,
        '& .MuiDrawer-paper': { width, borderColor: 'divider', overflowX: 'hidden', boxSizing: 'border-box',
          transition: `width ${layout.motion}ms` } }}>
      <Stack direction="row" alignItems="center" justifyContent={expanded ? 'space-between' : 'center'}
        sx={{ minHeight: layout.topbar, px: expanded ? 1.5 : .5, borderBottom: 1, borderColor: 'divider' }}>
        {expanded && <Typography component={Link} to="/" onClick={closeNavigation}
          sx={{ fontWeight: 750, color: 'text.primary', textDecoration: 'none', whiteSpace: 'nowrap' }}>Monitor Portal</Typography>}
        <Tooltip title={mobile ? 'Fechar navegação' : expanded ? 'Recolher navegação' : 'Expandir navegação'}>
          <IconButton size="small" aria-label={mobile ? 'Fechar navegação' : expanded ? 'Recolher navegação' : 'Expandir navegação'}
            onClick={() => mobile ? closeNavigation() : setCompact((value) => !value)}><MenuOpen fontSize="small" /></IconButton>
        </Tooltip>
      </Stack>
      <Box component="nav" aria-label="Navegação do Portal" sx={{ p: 1, overflowY: 'auto' }}>
        <List disablePadding>{primary.map((item) => navigationItem(item))}</List>
        {session.is_admin && <List disablePadding sx={{ mt: 1.5, pt: 1.5, borderTop: 1, borderColor: 'divider' }}>
          {management.map((item) => navigationItem(item))}
          <Tooltip title={expanded ? '' : 'Administração'} placement="right">
            <ListItemButton selected={adminRoute} aria-label="Administração" aria-expanded={expanded && showAdmin}
              onClick={() => { setAdminOpen(!expanded || !showAdmin); setCompact(false); }} sx={navStyle}>
              <ListItemIcon sx={iconStyle}><SettingsOutlined /></ListItemIcon>
              {expanded && <><ListItemText primary="Administração" primaryTypographyProps={{ fontSize: 13 }} />
                <ChevronRight sx={{ fontSize: 17, transform: showAdmin ? 'rotate(90deg)' : undefined }} /></>}
            </ListItemButton>
          </Tooltip>
          <Collapse in={expanded && showAdmin} unmountOnExit>
            <List disablePadding>{adminLinks.map((item) => navigationItem({ ...item, icon: <>{item.icon}</> }, true))}</List>
          </Collapse>
        </List>}
      </Box>
    </Drawer>
    <Box sx={{ minWidth: 0, flex: 1, width: 0 }}>
      <Stack component="header" direction="row" alignItems="center" gap={1.25}
        sx={{ minHeight: layout.topbar, px: { xs: 2, md: 3 }, position: 'sticky', top: 0, zIndex: 2,
          bgcolor: 'background.paper', borderBottom: 1, borderColor: 'divider' }}>
        {mobile && <IconButton aria-label="Abrir navegação" onClick={() => setMenuOpen(true)} size="small"><MenuOpen /></IconButton>}
        {adminRoute && pathname !== '/admin' && <Typography component={Link} to="/admin" color="text.secondary"
          sx={{ textDecoration: 'none', display: { xs: 'none', sm: 'inline' } }}>Administração /</Typography>}
        <Typography noWrap sx={{ fontWeight: 650, flex: 1 }}>{current}</Typography>
        <IconButton aria-label="Menu do usuário" aria-haspopup="menu" aria-expanded={Boolean(account)}
          size="small" onClick={(event) => setAccount(event.currentTarget)}>
          <Avatar alt="" src={session.avatar_url || undefined}
            sx={{ width: 29, height: 29, fontSize: 11, fontWeight: 750, bgcolor: colors.selected, color: colors.actionText }}>{initials}</Avatar>
        </IconButton>
        <Menu anchorEl={account} open={Boolean(account)} onClose={() => setAccount(null)}>
          <Typography sx={{ px: 2, py: 1, maxWidth: 250, overflowWrap: 'anywhere', fontWeight: 650 }}>{displayName}</Typography>
          {(Object.keys(themeOptions) as ThemePreference[]).map((value) =>
            <MenuItem key={value} selected={preference === value} onClick={() => { setPreference(value); setAccount(null); }}>
              Tema {themeOptions[value].toLocaleLowerCase('pt-BR')}
            </MenuItem>
          )}
          <MenuItem onClick={() => { setAccount(null); onLogout(); }}><ListItemIcon><Logout fontSize="small" /></ListItemIcon>Sair</MenuItem>
        </Menu>
      </Stack>
      <Box component="main" sx={{ p: { xs: 2, md: 3 }, maxWidth: 1700, mx: 'auto', minWidth: 0, overflowX: 'clip' }}>{children}</Box>
    </Box>
  </Box>;
}
