# NewsBot Ninja Android APK

This is a Capacitor Android shell for the existing Flask website. It loads the production service at:

https://newsbotninja3.onrender.com/

The website remains the source of truth for accounts, news, saved content and backend services. This wrapper does not copy or migrate user data.

## Build locally

```bash
cd android-wrapper
npm install
npx cap add android
npx cap sync android
cd android
./gradlew assembleDebug
```

APK output: `android/app/build/outputs/apk/debug/app-debug.apk`.

## Automated build

Push changes to this directory or run the **Build Android APK** workflow manually. GitHub Actions publishes the APK as an artifact.

The first build is a debug-signed APK suitable for direct installation/testing. A Play Store release requires a separately managed upload keystore and signing secrets.
