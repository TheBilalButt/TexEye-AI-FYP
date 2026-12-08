# Builds the Floor Operator Android APK locally -> build\TexEye_AI_FloorOperator.apk
#   powershell -ExecutionPolicy Bypass -File scripts\build-apk.ps1
# Uses the portable JDK 17 and Android SDK in %USERPROFILE%\TexEyeTools.
$ErrorActionPreference = 'Stop'
$Root   = Split-Path -Parent $PSScriptRoot
$Mobile = Join-Path $Root 'mobile'
$Tools  = Join-Path $env:USERPROFILE 'TexEyeTools'
$Log    = Join-Path $Root 'logs\gradle-apk.log'
New-Item -ItemType Directory -Force (Join-Path $Root 'logs'), (Join-Path $Root 'build') | Out-Null

$env:JAVA_HOME    = (Get-ChildItem (Join-Path $Tools 'jdk') -Directory | Select-Object -First 1).FullName
$env:ANDROID_HOME = Join-Path $Tools 'android-sdk'
$env:Path         = "$(Join-Path $Tools 'node');$env:JAVA_HOME\bin;$env:Path"
# Metro serves from mobile/ (metro.config.js adds the workspace root) so Gradle's relative entry file resolves.
$env:EXPO_NO_METRO_WORKSPACE_ROOT = '1'
$env:CI = '1'

if (-not (Test-Path (Join-Path $Mobile 'android\gradlew.bat'))) {
    Write-Host 'Generating the native Android project (expo prebuild)...'
    cmd /c "cd /d `"$Mobile`" && node `"$Root\node_modules\@expo\cli\build\bin\cli`" prebuild -p android --no-install"
    if ($LASTEXITCODE -ne 0) { throw 'expo prebuild failed' }
}
Set-Content (Join-Path $Mobile 'android\local.properties') ('sdk.dir=' + ($env:ANDROID_HOME -replace '\\', '\\')) -Encoding ascii

Write-Host "Building the APK (log: $Log)..."
$android = Join-Path $Mobile 'android'
cmd /c "cd /d `"$android`" && `"$android\gradlew.bat`" assembleRelease -PreactNativeArchitectures=arm64-v8a,armeabi-v7a > `"$Log`" 2>&1"
if ($LASTEXITCODE -ne 0) { Get-Content $Log -Tail 30; throw "Gradle build failed; see $Log" }

$apk = Join-Path $android 'app\build\outputs\apk\release\app-release.apk'
$dest = Join-Path $Root 'build\TexEye_AI_FloorOperator.apk'
Copy-Item $apk $dest -Force
Write-Host "APK ready: $dest" -ForegroundColor Green
