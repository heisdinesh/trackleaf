import { appendFile, mkdir } from "node:fs/promises";
import path from "node:path";

// Demo enquiries are appended, one JSON object per line, to web/.enquiries/enquiries.jsonl
// (git-ignored: it holds people's contact details). On hosting with a read-only or temporary
// disk, swap this for an email, Google Sheet or database integration.
const DIR = path.join(process.cwd(), ".enquiries");
const FILE = path.join(DIR, "enquiries.jsonl");

const FIELDS = {
	name: 100,
	phone: 20,
	email: 150,
	role: 80,
	state: 40,
	organisation: 150,
	message: 1500,
};

function clean(body) {
	const out = {};
	for (const [key, max] of Object.entries(FIELDS)) {
		const v = typeof body?.[key] === "string" ? body[key].trim() : "";
		out[key] = v.slice(0, max);
	}
	return out;
}

export async function POST(request) {
	let body;
	try {
		body = await request.json();
	} catch {
		return Response.json({ error: "Invalid request." }, { status: 400 });
	}

	const e = clean(body);
	if (!e.name) return Response.json({ error: "Please enter your name." }, { status: 400 });
	if (!e.role) return Response.json({ error: "Please tell us who you are." }, { status: 400 });
	if (!e.phone && !e.email) {
		return Response.json(
			{ error: "Please give a phone number or an email so we can reach you." },
			{ status: 400 }
		);
	}
	if (e.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e.email)) {
		return Response.json({ error: "That email doesn't look right." }, { status: 400 });
	}
	if (e.phone && !/^[+\d][\d\s-]{6,19}$/.test(e.phone)) {
		return Response.json({ error: "That phone number doesn't look right." }, { status: 400 });
	}

	try {
		await mkdir(DIR, { recursive: true });
		await appendFile(FILE, JSON.stringify({ ...e, receivedAt: new Date().toISOString() }) + "\n");
	} catch (err) {
		console.error("Could not save enquiry:", err);
		return Response.json(
			{ error: "We couldn't save your request. Please try again later." },
			{ status: 500 }
		);
	}

	return Response.json({ ok: true });
}
