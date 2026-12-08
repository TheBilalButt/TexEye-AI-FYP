// Monorepo set-up: the app imports ../shared (@texeye/shared) and packages hoisted to the
// repository's node_modules. Expo's defaults are kept and the workspace root is added to them,
// so this also works when Metro serves from mobile/ (EXPO_NO_METRO_WORKSPACE_ROOT=1, used for
// the release APK build: see scripts/build-apk.ps1).
const { getDefaultConfig } = require('expo/metro-config');
const path = require('path');

const projectRoot = __dirname;
const workspaceRoot = path.resolve(projectRoot, '..');
const config = getDefaultConfig(projectRoot);

config.watchFolders = Array.from(new Set([...(config.watchFolders ?? []), workspaceRoot]));
config.resolver.nodeModulesPaths = Array.from(new Set([
  ...(config.resolver.nodeModulesPaths ?? []),
  path.resolve(projectRoot, 'node_modules'),
  path.resolve(workspaceRoot, 'node_modules'),
]));

module.exports = config;
