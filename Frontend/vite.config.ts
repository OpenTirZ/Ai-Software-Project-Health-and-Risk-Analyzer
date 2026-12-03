import fs from 'node:fs';
import path from 'node:path';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig, loadEnv, type HtmlTagDescriptor, type Plugin } from 'vite';

const DEFAULT_PROD_SITE_URL = 'https://kavach-frontend-61js.onrender.com';

function resolveProdSiteUrl(rawValue?: string): string {
  const trimmed = (rawValue || '').trim().replace(/\/+$/, '');
  if (!trimmed) return DEFAULT_PROD_SITE_URL;
  try {
    const parsed = new URL(trimmed);
    const host = parsed.hostname.toLowerCase();
    if (
      (parsed.protocol === 'https:' || parsed.protocol === 'http:') &&
      host !== 'localhost' &&
      host !== '127.0.0.1'
    ) {
      return `${parsed.protocol}//${parsed.host}${parsed.pathname.replace(/\/+$/, '')}`;
    }
  } catch {
    // Fall back to default production URL if invalid
  }
  return DEFAULT_PROD_SITE_URL;
}

function seoBuildPlugin(siteUrl: string, verificationToken: string): Plugin {
  return {
    name: 'kavach-seo-meta-plugin',
    transformIndexHtml(html) {
      const normalizedHtml =
        siteUrl !== DEFAULT_PROD_SITE_URL
          ? html.split(DEFAULT_PROD_SITE_URL).join(siteUrl)
          : html;

      if (!verificationToken) {
        return normalizedHtml;
      }

      const tags: HtmlTagDescriptor[] = [
        {
          tag: 'meta',
          attrs: {
            name: 'google-site-verification',
            content: verificationToken,
          },
          injectTo: 'head',
        },
      ];
      return { html: normalizedHtml, tags };
    },
    writeBundle(options) {
      if (siteUrl === DEFAULT_PROD_SITE_URL || !options.dir) {
        return;
      }
      for (const filename of ['sitemap.xml', 'robots.txt']) {
        const target = path.join(options.dir, filename);
        if (fs.existsSync(target)) {
          const content = fs.readFileSync(target, 'utf8');
          fs.writeFileSync(
            target,
            content.split(DEFAULT_PROD_SITE_URL).join(siteUrl),
            'utf8',
          );
        }
      }
    },
  };
}

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const siteUrl = resolveProdSiteUrl(env.VITE_SITE_URL);
  const verificationToken = (env.VITE_GOOGLE_SITE_VERIFICATION || '').trim();

  return {
    plugins: [
      react(),
      tailwindcss(),
      seoBuildPlugin(siteUrl, verificationToken),
    ],
    build: {
      rolldownOptions: {
        output: {
          manualChunks(id) {
            if (id.includes('node_modules')) {
              if (id.includes('recharts') || id.includes('d3-')) {
                return 'vendor-charts';
              }
              if (id.includes('lucide-react')) {
                return 'vendor-icons';
              }
              if (
                id.includes('react-dom') ||
                id.includes('react-router') ||
                id.includes(`${path.sep}react${path.sep}`) ||
                id.includes('/react/')
              ) {
                return 'vendor-react';
              }
            }
          },
        },
      },
    },
  };
});
