/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'export',
  // REMOVED trailingSlash: true to prevent /index.txt RSC payload requests
  eslint: {
    ignoreDuringBuilds: true,
  },
  typescript: {
    ignoreBuildErrors: true,
  },
  images: {
    unoptimized: true,
  },
  // Disable Partial Prerendering to prevent .txt RSC payload generation
  experimental: {
    ppr: false,
  },
}

export default nextConfig
