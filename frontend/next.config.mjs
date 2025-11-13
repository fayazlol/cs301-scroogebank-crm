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
  // Next.js 14 doesn't have RSC prefetching issues with static export
  reactStrictMode: true,
  // Disable automatic static optimization that might trigger RSC requests
  swcMinify: true,
}

export default nextConfig
