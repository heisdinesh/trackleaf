const envConfig = require("./config/envConfig");
const app = require("./app");
const { connectWithDb, disconnectDb } = require("./config/db");
const logger = require("./utils/logger");

const port = envConfig.PORT;

connectWithDb().then(() => {
	const server = app.listen(port, () => {
		logger.info(`Server running on http://localhost:${port}`, {
			env: envConfig.NODE_ENV,
		});
	});

	const shutdown = (signal) => {
		logger.info(`${signal} received, shutting down`);
		server.close(async () => {
			await disconnectDb();
			process.exit(0);
		});
	};
	process.on("SIGINT", () => shutdown("SIGINT"));
	process.on("SIGTERM", () => shutdown("SIGTERM"));
});
