const healthErrorCodes = {
	SERVER_ERROR: {
		code: "SERVER_ERROR",
		message: "Internal server error.",
		statusCode: 500,
	},
	DATABASE_ERROR: {
		code: "DATABASE_ERROR",
		message: "Failed to connect to the database.",
		statusCode: 503,
	},
};

module.exports = healthErrorCodes;
