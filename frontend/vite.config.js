import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';
export default defineConfig({
    plugins: [react()],
    resolve: {
        alias: {
            '@': path.resolve(__dirname, './src'),
        },
    },
    server: {
        port: 5173,
        proxy: {
            '/api': {
                target: 'http://localhost:8000',
                changeOrigin: true,
            },
        },
    },
    build: {
        outDir: 'dist',
        sourcemap: true,
        rollupOptions: {
            output: {
                manualChunks(id) {
                    if (id.includes('node_modules')) {
                        if (id.includes('react-dom') || id.includes('react/'))
                            return 'vendor-react';
                        if (id.includes('react-router'))
                            return 'vendor-router';
                        if (id.includes('@tanstack/react-query'))
                            return 'vendor-query';
                        if (id.includes('framer-motion'))
                            return 'vendor-motion';
                    }
                },
            },
        },
    },
});
