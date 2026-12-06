import { useCallback, useRef, useState, type ReactNode } from 'react';
import { ActivityIndicator, Linking, Pressable, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { CameraView, useCameraPermissions, type BarcodeScanningResult } from 'expo-camera';
import { useFocusEffect, useNavigation } from '@react-navigation/native';
import { CameraOff, Flashlight, FlashlightOff, Keyboard, ScanLine } from 'lucide-react-native';
import { ApiError } from '@texeye/shared';
import { Banner, Button, Card, Field, Txt } from '../components/ui';
import { api } from '../api';
import { useStation } from '../station';
import { useTheme } from '../theme';

/**
 * UC-01 steps 1–4 with the phone camera: read the roll code from the QR label and ask the
 * shared back-end to check the roll and the machine. Nothing is created here.
 */
export function ScanScreen() {
  const t = useTheme();
  const nav = useNavigation<any>();
  const st = useStation();
  const [permission, requestPermission] = useCameraPermissions();
  const [active, setActive] = useState(false);
  const [torch, setTorch] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ title: string; text: string } | null>(null);
  const [manual, setManual] = useState(false);
  const [code, setCode] = useState('');
  const lock = useRef(false);                 // ignores repeated reads of the same label while checking
  const lastCode = useRef<{ code: string; at: number } | null>(null);

  useFocusEffect(useCallback(() => { setActive(true); lock.current = false; setError(null); return () => setActive(false); }, []));

  async function check(raw: string) {
    if (!st.machine) { setError({ title: 'No machine selected', text: 'Choose your inspection machine on the Home screen first.' }); return; }
    lock.current = true; setBusy(true); setError(null);
    try {
      const result = await api.checkRoll(raw, st.machine.machine_id);
      nav.navigate('RollDetails', { result });
    } catch (e) {
      const err = e instanceof ApiError ? e : null;
      const titles: Record<string, string> = {
        INVALID_ROLL_CODE: 'Not a TexEye AI label', ROLL_NOT_FOUND: 'Roll not registered', NETWORK_ERROR: 'No connection',
      };
      setError({ title: (err && titles[err.code]) ?? 'Could not check the roll', text: err?.message ?? 'Please try again.' });
    } finally { setBusy(false); }
  }

  function onScanned(r: BarcodeScanningResult) {
    if (lock.current || busy) return;
    const now = Date.now();
    if (lastCode.current && lastCode.current.code === r.data && now - lastCode.current.at < 2500 && error) return;
    lastCode.current = { code: r.data, at: now };
    check(r.data);
  }

  if (!permission) return <Centered><ActivityIndicator color={t.c.primary} /></Centered>;

  if (!permission.granted) {
    return (
      <Centered>
        <CameraOff size={40} color={t.c.textSecondary} />
        <Txt kind="h2" style={{ textAlign: 'center' }}>Camera permission needed</Txt>
        <Txt kind="small" style={{ textAlign: 'center' }}>TexEye AI uses the camera only to read the QR label of fabric rolls.</Txt>
        {permission.canAskAgain
          ? <Button title="Allow camera" onPress={requestPermission} style={{ alignSelf: 'stretch' }} />
          : <Button title="Open settings" onPress={() => Linking.openSettings()} style={{ alignSelf: 'stretch' }} />}
        <Button title="Type the roll code instead" variant="secondary" icon={Keyboard} onPress={() => setManual(true)} style={{ alignSelf: 'stretch' }} />
        {manual && <ManualEntry code={code} setCode={setCode} busy={busy} onSubmit={() => check(code)} />}
        {error && <View style={{ alignSelf: 'stretch' }}><Banner tone="critical"><Txt kind="body"><Txt kind="body" style={{ fontFamily: t.font.semibold }}>{error.title}. </Txt>{error.text}</Txt></Banner></View>}
      </Centered>
    );
  }

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: t.c.background }} edges={['top', 'left', 'right']}>
      <View style={{ padding: 20, paddingBottom: 12 }}>
        <Txt kind="title">Scan Roll QR Code</Txt>
        <Txt kind="small">{st.machine ? `Machine: ${st.machine.name}` : 'Choose a machine on the Home screen first'}</Txt>
      </View>
      <View style={{ flex: 1, marginHorizontal: 20, borderRadius: 16, overflow: 'hidden', backgroundColor: t.c.sidebar }}>
        {active && (
          <CameraView style={{ flex: 1 }} facing="back" enableTorch={torch}
            barcodeScannerSettings={{ barcodeTypes: ['qr'] }} onBarcodeScanned={busy || error ? undefined : onScanned} />
        )}
        <View pointerEvents="none" style={[StyleSheet.absoluteFill, { alignItems: 'center', justifyContent: 'center' }]}>
          <View style={{ width: 240, height: 240, borderWidth: 3, borderColor: t.c.primary, borderRadius: 18 }} />
          <Txt kind="small" color={t.c.sidebarText} style={{ marginTop: 16 }}>{busy ? 'Checking roll…' : 'Point the camera at the roll’s QR label'}</Txt>
        </View>
        <Pressable onPress={() => setTorch((v) => !v)} accessibilityRole="button" accessibilityLabel={torch ? 'Turn light off' : 'Turn light on'}
          style={{ position: 'absolute', right: 12, top: 12, width: 48, height: 48, borderRadius: 24, alignItems: 'center', justifyContent: 'center', backgroundColor: t.c.overlay }}>
          {torch ? <FlashlightOff size={22} color={t.c.sidebarText} /> : <Flashlight size={22} color={t.c.sidebarText} />}
        </Pressable>
        {busy && <View style={[StyleSheet.absoluteFill, { alignItems: 'center', justifyContent: 'center', backgroundColor: t.c.overlay }]}><ActivityIndicator size="large" color={t.c.primary} /></View>}
      </View>
      <View style={{ padding: 20, gap: 10 }}>
        {error && (
          <Card style={{ borderColor: t.status('critical').border, gap: 8 }}>
            <Txt kind="h2">{error.title}</Txt>
            <Txt kind="body">{error.text}</Txt>
            <Button title="Scan again" icon={ScanLine} onPress={() => { setError(null); lock.current = false; }} />
          </Card>
        )}
        {manual ? <ManualEntry code={code} setCode={setCode} busy={busy} onSubmit={() => check(code)} />
          : <Button title="Type the roll code" variant="secondary" icon={Keyboard} onPress={() => setManual(true)} />}
      </View>
    </SafeAreaView>
  );
}

function ManualEntry({ code, setCode, busy, onSubmit }: { code: string; setCode: (v: string) => void; busy: boolean; onSubmit: () => void }) {
  return (
    <View style={{ alignSelf: 'stretch' }}>
      <Field label="Roll code" value={code} onChangeText={setCode} autoCapitalize="characters" autoCorrect={false}
        placeholder="TX-20261206-0001" returnKeyType="search" onSubmitEditing={onSubmit} />
      <Button title="Check roll" onPress={onSubmit} loading={busy} disabled={!code.trim()} />
    </View>
  );
}

function Centered({ children }: { children: ReactNode }) {
  const t = useTheme();
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: t.c.background }}>
      <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24, gap: 14 }}>{children}</View>
    </SafeAreaView>
  );
}
