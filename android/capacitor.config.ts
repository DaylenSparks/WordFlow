import type { CapacitorConfig } from "@capacitor/cli";

const config: CapacitorConfig = {
  appId: "com.wordflow.app",
  appName: "WordFlow 词流",
  webDir: "dist",
  loggingBehavior: "none",
  android: {
    allowMixedContent: false,
    backgroundColor: "#F6F7FA",
  },
  server: {
    androidScheme: "https",
  },
};

export default config;
