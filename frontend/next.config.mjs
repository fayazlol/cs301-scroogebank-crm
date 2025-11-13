/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'export',
  eslint: {
    ignoreDuringBuilds: true,
  },
  typescript: {
    ignoreBuildErrors: true,
  },
  images: {
    unoptimized: true,
  },
  experimental: {
    ppr: false,
    // Disable server components and RSC for static export
    serverActions: false,
    serverComponentsExternalPackages: [],
  },
  reactStrictMode: true,
  // Disable automatic static optimization that might trigger RSC requests
  swcMinify: true,
}

export default nextConfig
