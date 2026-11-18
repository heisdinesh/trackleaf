const healthService = require("../services/healthService");
const healthErrorCodes = require("../utils/errorCodes/health");
const successHandler = require("../utils/successHandler");
const CustomError = require("../utils/customError");
const logger = require("../utils/logger");

/* Liveness: process is up ------------------------------------------------- */

exports.getHealthStatus = (req, res) => {
	successHandler(
		res,
		{ version: healthService.getAppVersion(), uptime: process.uptime() },
		"Service is up and running"
	);
};

/* Readiness: process + database ------------------------------------------ */

exports.getDbHealthStatus = async (req, res, next) => {
	try {
		const database = await healthService.checkDatabase();
		successHandler(
			res,
			{ version: healthService.getAppVersion(), database },
			"Service and database are healthy"
		);
	} catch (error) {
		logger.error("DB health check failed", {
			requestId: req.id,
			error: error.message,
		});
		next(new CustomError(healthErrorCodes.DATABASE_ERROR));
	}
};
