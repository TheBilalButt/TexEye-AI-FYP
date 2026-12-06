// Monorepo set-up: Expo SDK 52's default Metro config detects the npm workspace and
// already watches the repository root, so the app can import ../shared (@texeye/shared).
const { getDefaultConfig } = require('expo/metro-config');

module.exports = getDefaultConfig(__dirname);
