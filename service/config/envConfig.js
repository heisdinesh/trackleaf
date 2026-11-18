require("dotenv").config();

const envConfig = {
	NODE_ENV: process.env.NODE_ENV || "development",
	PORT: process.env.PORT || 8001,
	FRONTEND_URL: process.env.FRONTEND_URL || "http://localhost:3001",
	ALLOWED_ORIGINS: (process.env.ALLOWED_ORIGINS || "http://localhost:3001")
		.split(",")
		.map((origin) => origin.trim())
		.filter(Boolean),
	DATABASE_URL: process.env.DATABASE_URL,
	REQUEST_BODY_LIMIT: process.env.REQUEST_BODY_LIMIT || "1mb",
};

module.exports = envConfig;
