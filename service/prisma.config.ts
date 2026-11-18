import "dotenv/config";
import path from "node:path";
import { defineConfig } from "prisma/config";

// With a Prisma config file present, Prisma no longer auto-loads `.env`,
// so load it explicitly.
export default defineConfig({
	schema: path.join("prisma", "schema.prisma"),
});
