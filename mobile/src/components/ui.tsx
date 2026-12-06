import { useState, type ReactNode } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, TextInput, View, type TextInputProps, type ViewStyle } from 'react-native';
import { AlertTriangle, CheckCircle2, CircleDashed, Clock3, Eye, EyeOff, Info, Loader2, PauseCircle, XCircle, type LucideIcon } from 'lucide-react-native';
import { label, toneOf } from '@texeye/shared';
import { useTheme } from '../theme';

/** Shared mobile components. Touch targets are at least 48 dp; primary actions are 56 dp. */

export function Txt({ children, kind = 'body', style, color, numberOfLines }:
  { children: ReactNode; kind?: 'title' | 'h2' | 'body' | 'small' | 'label' | 'mono'; style?: object; color?: string; numberOfLines?: number }) {
  const t = useTheme();
  const base = {
    title: { fontSize: 24, fontFamily: t.font.semibold, color: t.c.text, letterSpacing: -0.3 },
    h2: { fontSize: 17, fontFamily: t.font.semibold, color: t.c.text },
    body: { fontSize: 15, fontFamily: t.font.regular, color: t.c.text, lineHeight: 21 },
    small: { fontSize: 13, fontFamily: t.font.regular, color: t.c.textSecondary, lineHeight: 18 },
    label: { fontSize: 12, fontFamily: t.font.medium, color: t.c.textSecondary, letterSpacing: 0.6, textTransform: 'uppercase' as const },
    mono: { fontSize: 17, fontFamily: t.font.semibold, color: t.c.text, letterSpacing: 0.4 },
  }[kind];
  return <Text style={[base, color ? { color } : null, style]} numberOfLines={numberOfLines}>{children}</Text>;
}

export function Button({ title, onPress, variant = 'primary', icon: Icon, loading, disabled, style, accessibilityHint }:
  { title: string; onPress: () => void; variant?: 'primary' | 'secondary' | 'ghost' | 'danger'; icon?: LucideIcon; loading?: boolean; disabled?: boolean; style?: ViewStyle; accessibilityHint?: string }) {
  const t = useTheme();
  const off = disabled || loading;
  const colors = {
    primary: { bg: t.c.primary, fg: t.c.primaryText, border: t.c.primary },
    secondary: { bg: t.c.surfaceRaised, fg: t.c.text, border: t.c.border },
    ghost: { bg: 'transparent', fg: t.c.textSecondary, border: 'transparent' },
    danger: { bg: 'transparent', fg: t.status('critical').fg, border: t.status('critical').border },
  }[variant];
  return (
    <Pressable onPress={onPress} disabled={off} accessibilityRole="button" accessibilityState={{ disabled: !!off, busy: !!loading }}
      accessibilityHint={accessibilityHint}
      style={({ pressed }) => [{
        minHeight: variant === 'primary' ? t.touch.primary : t.touch.min, borderRadius: t.radius.md, borderWidth: 1,
        backgroundColor: colors.bg, borderColor: colors.border, paddingHorizontal: 18, flexDirection: 'row',
        alignItems: 'center', justifyContent: 'center', gap: 10, opacity: off ? 0.45 : pressed ? 0.85 : 1,
      }, style]}>
      {loading ? <ActivityIndicator color={colors.fg} /> : Icon ? <Icon size={20} color={colors.fg} /> : null}
      <Text style={{ color: colors.fg, fontSize: 16, fontFamily: variant === 'primary' ? t.font.semibold : t.font.medium }}>{title}</Text>
    </Pressable>
  );
}

export function Card({ children, style }: { children: ReactNode; style?: ViewStyle }) {
  const t = useTheme();
  return <View style={[{ backgroundColor: t.c.surface, borderColor: t.c.border, borderWidth: 1, borderRadius: t.radius.lg, padding: 16 }, style]}>{children}</View>;
}

export function Divider() {
  const t = useTheme();
  return <View style={{ height: StyleSheet.hairlineWidth, backgroundColor: t.c.border, marginVertical: 12 }} />;
}

export function Field({ label: text, error, secure, ...rest }: TextInputProps & { label: string; error?: string; secure?: boolean }) {
  const t = useTheme();
  const [show, setShow] = useState(false);
  const [focus, setFocus] = useState(false);
  return (
    <View style={{ marginBottom: 16 }}>
      <Txt kind="small" style={{ fontFamily: t.font.medium, color: t.c.text, marginBottom: 6 }}>{text}</Txt>
      <View style={{
        flexDirection: 'row', alignItems: 'center', minHeight: t.touch.min, borderRadius: t.radius.sm, borderWidth: 1,
        borderColor: error ? t.status('critical').fg : focus ? t.c.primary : t.c.border, backgroundColor: t.c.background,
      }}>
        <TextInput {...rest} secureTextEntry={secure && !show} placeholderTextColor={t.c.textMuted} accessibilityLabel={text}
          onFocus={() => setFocus(true)} onBlur={() => setFocus(false)}
          style={{ flex: 1, color: t.c.text, fontSize: 16, fontFamily: t.font.regular, paddingHorizontal: 14, paddingVertical: 12 }} />
        {secure && (
          <Pressable onPress={() => setShow((s) => !s)} accessibilityRole="button" accessibilityLabel={show ? 'Hide password' : 'Show password'}
            style={{ width: 48, height: 48, alignItems: 'center', justifyContent: 'center' }}>
            {show ? <EyeOff size={20} color={t.c.textSecondary} /> : <Eye size={20} color={t.c.textSecondary} />}
          </Pressable>
        )}
      </View>
      {error ? <Txt kind="small" color={t.status('critical').fg} style={{ marginTop: 6 }}>{error}</Txt> : null}
    </View>
  );
}

const ICON: Record<string, LucideIcon> = {
  Accepted: CheckCircle2, Rejected: XCircle, NeedsReview: AlertTriangle, Incomplete: CircleDashed, Registered: CircleDashed,
  InInspection: Loader2, Inspected: CheckCircle2, Stored: CheckCircle2, Disposed: XCircle, Ready: Clock3, Running: Loader2,
  Cancelled: PauseCircle, Ended: CheckCircle2,
};
/** Status chip: text label + icon, never colour alone. */
export function StatusChip({ value, text }: { value: string; text?: string }) {
  const t = useTheme();
  const s = t.status(toneOf(value));
  const Icon = ICON[value] ?? CircleDashed;
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6, alignSelf: 'flex-start', paddingHorizontal: 10, height: 28, borderRadius: 999, borderWidth: 1, borderColor: s.border, backgroundColor: s.bg }}>
      <Icon size={14} color={s.fg} />
      <Text style={{ color: s.fg, fontSize: 13, fontFamily: t.font.medium }}>{text ?? label(value)}</Text>
    </View>
  );
}

export function Banner({ tone = 'info', children }: { tone?: 'info' | 'critical' | 'review' | 'success'; children: ReactNode }) {
  const t = useTheme();
  const s = t.status(tone);
  const Icon = tone === 'critical' ? XCircle : tone === 'review' ? AlertTriangle : tone === 'success' ? CheckCircle2 : Info;
  return (
    <View accessibilityRole="alert" style={{ flexDirection: 'row', gap: 10, padding: 14, borderRadius: t.radius.md, borderWidth: 1, borderColor: s.border, backgroundColor: s.bg, marginBottom: 16 }}>
      <Icon size={20} color={s.fg} />
      <View style={{ flex: 1 }}>{typeof children === 'string' ? <Txt kind="body">{children}</Txt> : children}</View>
    </View>
  );
}

export function Row({ k, v, mono }: { k: string; v: ReactNode; mono?: boolean }) {
  const t = useTheme();
  return (
    <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 10, gap: 12 }}>
      <Txt kind="small">{k}</Txt>
      {typeof v === 'string' ? <Txt kind="body" style={{ fontFamily: mono ? t.font.semibold : t.font.medium, flexShrink: 1, textAlign: 'right' }}>{v}</Txt> : v}
    </View>
  );
}
