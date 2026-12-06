import { useState } from 'react';
import { Modal, Pressable, View } from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { ChevronRight, KeyRound, LogOut, Moon, Sun } from 'lucide-react-native';
import { Button, Card, Divider, Row, Txt } from '../components/ui';
import { Screen } from '../components/Screen';
import { useAuth } from '../auth';
import { getServer } from '../api';
import { useTheme, useThemeToggle } from '../theme';

/** Account information, Change Password (UC-29) and Sign Out (UC-28). */
export function AccountScreen() {
  const t = useTheme();
  const toggle = useThemeToggle();
  const nav = useNavigation<any>();
  const { me, signOut } = useAuth();
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  return (
    <Screen>
      <Txt kind="title">Account</Txt>
      <Card>
        <Row k="Name" v={me?.name ?? ''} />
        <Row k="Username" v={me?.username ?? ''} />
        <Row k="Role" v={me?.role_name ?? ''} />
        <Row k="Server" v={getServer()} />
      </Card>
      <Card style={{ paddingVertical: 4 }}>
        <Item icon={KeyRound} text="Change Password" onPress={() => nav.navigate('ChangePassword')} />
        <Divider />
        <Item icon={t.mode === 'dark' ? Sun : Moon} text={t.mode === 'dark' ? 'Use light mode' : 'Use dark mode'} onPress={toggle} />
      </Card>
      <Button title="Sign Out" icon={LogOut} variant="danger" onPress={() => setConfirm(true)} />
      <Modal visible={confirm} transparent animationType="fade" onRequestClose={() => setConfirm(false)}>
        <View style={{ flex: 1, backgroundColor: t.c.overlay, justifyContent: 'center', padding: 20 }}>
          <Card style={{ padding: 20, gap: 12 }}>
            <Txt kind="h2">Sign out?</Txt>
            <Txt kind="body">You will need your username and password to sign in again.</Txt>
            <View style={{ flexDirection: 'row', gap: 10, marginTop: 8 }}>
              <Button title="Stay signed in" variant="secondary" style={{ flex: 1 }} onPress={() => setConfirm(false)} />
              <Button title="Sign Out" variant="danger" style={{ flex: 1 }} loading={busy}
                onPress={async () => { setBusy(true); await signOut(); }} />
            </View>
          </Card>
        </View>
      </Modal>
    </Screen>
  );
}

function Item({ icon: Icon, text, onPress }: { icon: typeof KeyRound; text: string; onPress: () => void }) {
  const t = useTheme();
  return (
    <Pressable onPress={onPress} accessibilityRole="button" style={{ flexDirection: 'row', alignItems: 'center', gap: 14, minHeight: 56 }}>
      <Icon size={20} color={t.c.primary} />
      <Txt kind="body" style={{ flex: 1 }}>{text}</Txt>
      <ChevronRight size={20} color={t.c.textSecondary} />
    </Pressable>
  );
}
