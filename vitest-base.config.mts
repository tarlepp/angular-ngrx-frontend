import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    // Angular builds the tested code in memory, so Vitest doesn't notice when it has changed. With this cache
    // tests would be run against old code.
    fsModuleCache: false,
  },
});
