import { ActivityIndicator, View } from 'react-native';
import { DarkTheme, DefaultTheme, NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { Inter_400Regular, Inter_500Medium, Inter_600SemiBold, Inter_700Bold, useFonts } from '@expo-google-fonts/inter';
import { House, ScanLine, UserRound } from 'lucide-react-native';
import { AuthProvider, useAuth } from './src/auth';
import { StationProvider } from './src/station';
import { ThemeProvider, useTheme } from './src/theme';
import { AccountScreen } from './src/screens/AccountScreen';
import { ChangePasswordScreen } from './src/screens/ChangePasswordScreen';
import { HomeScreen } from './src/screens/HomeScreen';
import { RollDetailsScreen } from './src/screens/RollDetailsScreen';
import { ScanScreen } from './src/screens/ScanScreen';
import { SignInScreen } from './src/screens/SignInScreen';

const Stack = createNativeStackNavigator();
const Tabs = createBottomTabNavigator();

/** Three tabs only — Home, Scan, Account — one main action per screen (SRDS 4.3.4). */
function OperatorTabs() {
  const t = useTheme();
  return (
    <Tabs.Navigator screenOptions={{
      headerShown: false,
      tabBarActiveTintColor: t.c.primary, tabBarInactiveTintColor: t.c.textSecondary,
      tabBarStyle: { backgroundColor: t.c.surface, borderTopColor: t.c.border, height: 64, paddingBottom: 8, paddingTop: 6 },
      tabBarLabelStyle: { fontFamily: t.font.medium, fontSize: 12 },
    }}>
      <Tabs.Screen name="Home" component={HomeScreen} options={{ tabBarIcon: ({ color }) => <House color={color} size={24} /> }} />
      <Tabs.Screen name="Scan" component={ScanScreen} options={{ tabBarIcon: ({ color }) => <ScanLine color={color} size={24} /> }} />
      <Tabs.Screen name="Account" component={AccountScreen} options={{ tabBarIcon: ({ color }) => <UserRound color={color} size={24} /> }} />
    </Tabs.Navigator>
  );
}

function Root() {
  const t = useTheme();
  const { me, ready } = useAuth();
  const base = t.mode === 'dark' ? DarkTheme : DefaultTheme;
  const navTheme = { ...base, colors: { ...base.colors, background: t.c.background, card: t.c.surface, text: t.c.text, border: t.c.border, primary: t.c.primary } };
  if (!ready) return <View style={{ flex: 1, backgroundColor: t.c.background, alignItems: 'center', justifyContent: 'center' }}><ActivityIndicator color={t.c.primary} /></View>;
  return (
    <NavigationContainer theme={navTheme}>
      {me ? (
        <StationProvider>
          <Stack.Navigator screenOptions={{ headerStyle: { backgroundColor: t.c.background }, headerTintColor: t.c.text, headerTitleStyle: { fontFamily: t.font.semibold }, headerShadowVisible: false }}>
            <Stack.Screen name="Tabs" component={OperatorTabs} options={{ headerShown: false }} />
            <Stack.Screen name="RollDetails" component={RollDetailsScreen} options={{ title: 'Roll details' }} />
            <Stack.Screen name="ChangePassword" component={ChangePasswordScreen} options={{ title: 'Change Password' }} />
          </Stack.Navigator>
        </StationProvider>
      ) : (
        <Stack.Navigator screenOptions={{ headerShown: false }}>
          <Stack.Screen name="SignIn" component={SignInScreen} />
        </Stack.Navigator>
      )}
    </NavigationContainer>
  );
}

export default function App() {
  const [fontsLoaded] = useFonts({ Inter_400Regular, Inter_500Medium, Inter_600SemiBold, Inter_700Bold });
  if (!fontsLoaded) return null;
  return (
    <SafeAreaProvider>
      <ThemeProvider>
        <AuthProvider>
          <Root />
        </AuthProvider>
      </ThemeProvider>
    </SafeAreaProvider>
  );
}
