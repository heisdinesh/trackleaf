const { Prisma } = require("@prisma/client");
const envConfig = require("../config/envConfig");
const logger = require("./logger");

class CustomError extends Error {
	constructor({ code, message, statusCode, data }) {
		super(message);
		this.code = code;
		this.statusCode = statusCode || 500;
		if (data !== undefined) this.data = data;
	}

	// Express error-handling middleware (must keep 4 args).
	// eslint-disable-next-line no-unused-vars
	static handleError(err, req, res, next) {
		let statusCode = err.statusCode || 500;
		let message = err.message;
		let code = err.code || "UNKNOWN_ERROR";

		const isPrismaError =
			err instanceof Prisma.PrismaClientKnownRequestError ||
			err instanceof Prisma.PrismaClientUnknownRequestError ||
			err instanceof Prisma.PrismaClientRustPanicError ||
			err instanceof Prisma.PrismaClientInitializationError ||
			err instanceof Prisma.PrismaClientValidationError;

		if (
			isPrismaError ||
			(statusCode >= 500 && !(err instanceof CustomError))
		) {
			logger.error(isPrismaError ? "Database error" : "Unhandled error", {
				requestId: req?.id,
				path: req?.path,
				method: req?.method,
				error: err.message,
			});
			statusCode = 500;
			message = "Something went wrong";
			code = "INTERNAL_SERVER_ERROR";
		} else if (statusCode >= 500) {
			logger.error("Server error", {
				requestId: req?.id,
				path: req?.path,
				code,
				error: message,
			});
		}

		const body = {
			data: err.data ?? null,
			success: false,
			message,
			error: { code, message, statusCode },
		};

		if (envConfig.NODE_ENV === "development") {
			body.rawError = {
				name: err.name,
				message: err.message,
				stack: err.stack,
			};
		}

		res.status(statusCode).json(body);
	}
}

module.exports = CustomError;
