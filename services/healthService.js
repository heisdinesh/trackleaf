const { prisma } = require("../config/db");
const { version } = require("../package.json");

const getAppVersion = () => version;

// Round-trips a trivial query so the check reflects real DB reachability.
const checkDatabase = async () => {
	const start = process.hrtime.bigint();
	await prisma.$queryRaw`SELECT 1`;
	const latencyMs = Number(process.hrtime.bigint() - start) / 1e6;
	return { status: "up", latencyMs: Math.round(latencyMs) };
};

module.exports = { getAppVersion, checkDatabase };
