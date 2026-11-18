const { PrismaClient } = require("@prisma/client");
const logger = require("../utils/logger");

const prisma = new PrismaClient();

async function connectWithDb() {
	try {
		await prisma.$connect();
		logger.info("Database connected successfully with Prisma (PostgreSQL)");
	} catch (err) {
		logger.error("DB connection failed", { error: err.message });
		process.exit(1);
	}
}

async function disconnectDb() {
	await prisma.$disconnect();
}

module.exports = { prisma, connectWithDb, disconnectDb };
