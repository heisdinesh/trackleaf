/** @type {import('next').NextConfig} */
const nextConfig = {
	// The farmer app (/advice, /shelf-life) is hidden from the public site for now: those URLs
	// redirect to the landing page. Set SHOW_APP=true (e.g. in .env) to open them again.
	async redirects() {
		if (process.env.SHOW_APP === "true") return [];
		return ["/advice", "/shelf-life"].map((source) => ({
			source,
			destination: "/",
			permanent: false,
		}));
	},
};

export default nextConfig;
