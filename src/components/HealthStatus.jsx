"use client";

import { useEffect, useState } from "react";
import { getDbHealth } from "@/services/healthService";

export default function HealthStatus() {
	const [state, setState] = useState({ loading: true });

	useEffect(() => {
		getDbHealth()
			.then((res) => setState({ ok: true, data: res.data }))
			.catch((err) =>
				setState({
					ok: false,
					message:
						err.response?.data?.message ||
						err.message ||
						"Service unreachable",
				})
			);
	}, []);

	if (state.loading) return <p>Checking backend…</p>;
	if (!state.ok)
		return <p className="status down">Backend: {state.message}</p>;

	return (
		<p className="status up">
			Backend v{state.data.version} · DB {state.data.database.status} (
			{state.data.database.latencyMs} ms)
		</p>
	);
}
