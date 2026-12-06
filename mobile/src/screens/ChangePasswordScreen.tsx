import { useState } from 'react';
import { useNavigation } from '@react-navigation/native';
import { KeyRound } from 'lucide-react-native';
import { ApiError } from '@texeye/shared';
import { Banner, Button, Card, Field } from '../components/ui';
import { Screen } from '../components/Screen';
import { api } from '../api';

/** UC-29 Change Password (mobile). */
export function ChangePasswordScreen() {
  const nav = useNavigation<any>();
  const [f, setF] = useState({ current: '', next: '', confirm: '' });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);

  async function submit() {
    const e: Record<string, string> = {};
    if (!f.current) e.current_password = 'Enter your current password.';
    if (!f.next) e.new_password = 'Enter a new password.';
    if (f.next !== f.confirm) e.confirm_password = 'The new passwords do not match.';
    setErrors(e); setError(null); setDone(false);
    if (Object.keys(e).length) return;
    setBusy(true);
    try {
      await api.changePassword(f.current, f.next, f.confirm);
      setF({ current: '', next: '', confirm: '' }); setDone(true);
    } catch (err) {
      if (err instanceof ApiError) { setErrors(err.fieldErrors()); setError(err.message); }
      else setError('The password was not changed.');
    } finally { setBusy(false); }
  }

  return (
    <Screen footer={<>
      <Button title="Change Password" icon={KeyRound} onPress={submit} loading={busy} />
      <Button title={done ? 'Back to Account' : 'Cancel'} variant="ghost" onPress={() => nav.goBack()} />
    </>}>
      {done && <Banner tone="success">Your password has been changed.</Banner>}
      {error && <Banner tone="critical">{error}</Banner>}
      <Card>
        <Field label="Current password" secure value={f.current} onChangeText={(v) => setF({ ...f, current: v })} error={errors.current_password} autoCapitalize="none" />
        <Field label="New password" secure value={f.next} onChangeText={(v) => setF({ ...f, next: v })} error={errors.new_password} autoCapitalize="none" />
        <Field label="Confirm new password" secure value={f.confirm} onChangeText={(v) => setF({ ...f, confirm: v })} error={errors.confirm_password} autoCapitalize="none" />
      </Card>
    </Screen>
  );
}
