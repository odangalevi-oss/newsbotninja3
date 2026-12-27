import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.odanga.newsbotninja',
  appName: 'NewsBot Ninja',
  webDir: 'www',
  server: {
    url: 'https://newsbotninja3.onrender.com/',
    cleartext: false,
    androidScheme: 'https'
  },
  android: {
    allowMixedContent: false
  }
};

export default config;
