const { createLogger, format, transports } = require("winston");
const envConfig = require("../config/envConfig");

const { combine, timestamp, printf, colorize, errors, json } = format;

const devFormat = combine(
	colorize(),
	timestamp({ format: "HH:mm:ss" }),
	errors({ stack: true }),
	printf(({ level, message, timestamp, stack, ...meta }) => {
		const extras = Object.keys(meta).length
			? ` ${JSON.stringify(meta)}`
			: "";
		return `${timestamp} ${level}: ${stack || message}${extras}`;
	})
);

const prodFormat = combine(timestamp(), errors({ stack: true }), json());

const logger = createLogger({
	level: envConfig.NODE_ENV === "development" ? "debug" : "info",
	format: envConfig.NODE_ENV === "development" ? devFormat : prodFormat,
	transports: [new transports.Console()],
});

module.exports = logger;
