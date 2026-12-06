import { useState } from 'react';
import { Modal, Pressable, View } from 'react-native';
import { LogIn, Server } from 'lucide-react-native';
import { ApiError } from '@texeye/shared';
import { Banner, Button, Card, Field, Txt } from '../components/ui';
import { Screen } from '../components/Screen';
import { LogoMark } from '../components/Logo';
import { getServer, setServer } from '../api';
import { useAuth } from '../auth';
import { useTheme } from '../theme';

/** UC-07 Sign In (mobile) — Floor Operators only; the server rejects other roles. */
export function SignInScreen() {
  const t = useTheme();
  const { signIn, notice, clearNotice } = useAuth();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState<{ username?: string; password?: string }>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [serverOpen, setServerOpen] = useState(false);

  async function submit() {
    const e: typeof errors = {};
    if (!username.trim()) e.username = 'Enter your username.';
    if (!password) e.password = 'Enter your password.';
    setErrors(e); setError(null); clearNotice();
    if (Object.keys(e).length) return;
    setBusy(true);
    try { await signIn(username.trim(), password); }
    catch (err) { setPassword(''); setError(err instanceof ApiError ? err.message : 'Sign-in failed. Please try again.'); }
    finally { setBusy(false); }
  }

  return (
    <Screen>
      <View style={{ alignItems: 'center', marginTop: 32, marginBottom: 24, gap: 14 }}>
        <LogoMark size={64} />
        <Txt kind="title">TexEye AI</Txt>
        <Txt kind="small">Floor Operator sign in</Txt>
      </View>
      {notice && <Banner tone="info">{notice}</Banner>}
      {error && <Banner tone="critical">{error}</Banner>}
      <Card style={{ padding: 20 }}>
        <Field label="Username" value={username} onChangeText={setUsername} autoCapitalize="none" autoCorrect={false}
          autoComplete="username" textContentType="username" returnKeyType="next" error={errors.username} />
        <Field label="Password" value={password} onChangeText={setPassword} secure autoCapitalize="none" autoComplete="password"
          textContentType="password" returnKeyType="go" onSubmitEditing={submit} error={errors.password} />
        <Button title={busy ? 'Signing in…' : 'Sign In'} icon={LogIn} onPress={submit} loading={busy} />
      </Card>
      <Pressable onPress={() => setServerOpen(true)} accessibilityRole="button" accessibilityLabel="Server address"
        style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8, minHeight: 48 }}>
        <Server size={16} color={t.c.textMuted} />
        <Txt kind="small" color={t.c.textMuted}>Server: {getServer()}</Txt>
      </Pressable>
      <ServerDialog open={serverOpen} onClose={() => setServerOpen(false)} />
    </Screen>
  );
}

function ServerDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const t = useTheme();
  const [url, setUrl] = useState(getServer());
  const [err, setErr] = useState<string | undefined>();
  return (
    <Modal visible={open} transparent animationType="fade" onRequestClose={onClose}>
      <View style={{ flex: 1, backgroundColor: t.c.overlay, justifyContent: 'center', padding: 20 }}>
        <Card style={{ padding: 20 }}>
          <Txt kind="h2" style={{ marginBottom: 6 }}>Server address</Txt>
          <Txt kind="small" style={{ marginBottom: 16 }}>The TexEye AI server on the mill’s local network, for example http://192.168.1.10:8000</Txt>
          <Field label="Address" value={url} onChangeText={setUrl} autoCapitalize="none" autoCorrect={false} keyboardType="url" error={err} />
          <View style={{ flexDirection: 'row', gap: 10 }}>
            <Button title="Cancel" variant="secondary" onPress={onClose} style={{ flex: 1 }} />
            <Button title="Save" style={{ flex: 1 }} onPress={async () => {
              if (!/^https?:\/\/[^\s/]+/.test(url.trim())) { setErr('Start with http:// or https://'); return; }
              await setServer(url); setErr(undefined); onClose();
            }} />
          </View>
        </Card>
      </View>
    </Modal>
  );
}
