import { ArrowForward, LockOutlined } from '@mui/icons-material';
import { Alert, Box, Button, Collapse, Paper, Stack, TextField, Typography } from '@mui/material';
import { useState } from 'react';
import type { FormEvent } from 'react';
import { BtgLogo } from '../components/BrandIdentity';
import ParticlesBackground from '../components/ParticlesBackground';
import { API_BASE_URL } from '../services/api';

export default function ModernLogin({ onLogin }: { onLogin: () => Promise<void> }) {
  const [local, setLocal] = useState(false);
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError('');
    try {
      const response = await fetch(`${API_BASE_URL}/auth/local/login`, {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ password }),
      });
      if (!response.ok) {
        throw new Error(response.status === 429 ? 'Muitas tentativas. Tente mais tarde.' : 'Senha inválida ou login local indisponível.');
      }
      await onLogin();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Falha no login.');
    } finally {
      setBusy(false);
    }
  }

  return <Box component="main" sx={{ minHeight: '100dvh', display: 'grid', placeItems: 'center', position: 'relative',
    isolation: 'isolate', overflow: 'hidden', bgcolor: 'background.default', p: 2,
    '& .rmp-particles-field': { opacity: .55, background: 'none' },
    '& .rmp-particle': { bgcolor: 'primary.main' } }}>
    <ParticlesBackground />
    <Paper variant="outlined" sx={{ position: 'relative', width: 'min(100%, 390px)', p: { xs: 3, sm: 4 } }}>
      <Stack spacing={3}>
        <Stack spacing={1.75} alignItems="flex-start">
          <Box sx={(theme) => ({ borderRadius: 1, ...(theme.palette.mode === 'dark' ? { bgcolor: '#fff', px: 1, py: .5 } : {}) })}>
            <BtgLogo hideTextFallback />
          </Box>
          <Typography component="h1" variant="h5">RabbitMQ Monitor Portal</Typography>
        </Stack>
        <Stack spacing={1}>
          <Button component="a" href={`${API_BASE_URL}/auth/login`} variant="contained" fullWidth
            endIcon={<ArrowForward fontSize="small" />} sx={{ minHeight: 42 }}>Entrar com SSO</Button>
          <Button variant="text" color="secondary" fullWidth startIcon={<LockOutlined fontSize="small" />}
            aria-expanded={local} aria-controls="portal-local-login" disabled={busy}
            onClick={() => { setLocal((value) => !value); setError(''); }}>
            Entrar com usuário local
          </Button>
        </Stack>
        <Collapse in={local} unmountOnExit>
          <Stack component="form" id="portal-local-login" onSubmit={submit} spacing={1.5}>
            {error && <Alert severity="error">{error}</Alert>}
            <TextField label="Senha" type="password" required fullWidth autoComplete="current-password"
              value={password} onChange={(event) => setPassword(event.target.value)} />
            <Button type="submit" variant="outlined" disabled={busy}>{busy ? 'Autenticando…' : 'Entrar'}</Button>
          </Stack>
        </Collapse>
      </Stack>
    </Paper>
  </Box>;
}
