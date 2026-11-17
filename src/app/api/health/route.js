export function GET() {
	return Response.json({
		data: { status: "ok" },
		success: true,
		message: "Web app is up and running",
		error: null,
	});
}
