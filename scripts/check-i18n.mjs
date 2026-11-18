// Every language must have exactly the English keys, with the same {placeholders}.
import { readdirSync } from "node:fs";

const dir = new URL("../src/i18n/messages/", import.meta.url);
const MESSAGES = {};
for (const f of readdirSync(dir).filter((f) => f.endsWith(".js")))
	MESSAGES[f.slice(0, -3)] = (await import(new URL(f, dir))).default;

const en = MESSAGES.en;
const vars = (s) =>
	[...s.matchAll(/\{(\w+)\}/g)]
		.map((m) => m[1])
		.sort()
		.join(",");
const problems = [];
for (const [lang, msgs] of Object.entries(MESSAGES)) {
	for (const k of Object.keys(en)) {
		if (!(k in msgs)) problems.push(`${lang}: missing ${k}`);
		else if (vars(msgs[k]) !== vars(en[k]))
			problems.push(`${lang}: placeholders differ in ${k}`);
	}
	for (const k of Object.keys(msgs))
		if (!(k in en)) problems.push(`${lang}: unknown key ${k}`);
}
if (problems.length) {
	console.error(problems.join("\n"));
	process.exit(1);
}
console.log(
	`i18n OK: ${Object.keys(MESSAGES).length} languages x ${Object.keys(en).length} keys`
);
