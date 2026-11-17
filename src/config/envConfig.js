const envConfig = {
	NEXT_PUBLIC_SERVER: process.env.NEXT_PUBLIC_SERVER,
	NEXT_PUBLIC_FORECAST_API:
		process.env.NEXT_PUBLIC_FORECAST_API || "http://localhost:8010",
	NEXT_PUBLIC_NODE_ENV: process.env.NEXT_PUBLIC_NODE_ENV,
};

export default envConfig;
