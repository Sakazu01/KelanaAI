import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Other sites may not frame the app (clickjacking) or make the browser guess file types.
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
    ];
  },
  images: {
    remotePatterns: [
      { protocol: "https", hostname: "thumb.wikimedia.org", pathname: "/**" },
    ],
  },
};

export default nextConfig;
