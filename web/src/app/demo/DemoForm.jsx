"use client";

import { useState } from "react";

const ROLES = [
	"Farmer",
	"Farmer Producer Organisation (FPO)",
	"Trader / mandi participant",
	"Aggregator",
	"Warehouse / post-harvest operator",
	"Investor / partner",
	"Other",
];

const STATES = ["Karnataka", "Maharashtra", "Rajasthan", "Uttar Pradesh", "Other"];

export default function DemoForm() {
	const [status, setStatus] = useState("idle"); // idle | sending | done | error
	const [error, setError] = useState("");

	async function onSubmit(e) {
		e.preventDefault();
		const form = e.currentTarget;
		const data = Object.fromEntries(new FormData(form));
		if (!data.phone && !data.email) {
			setError("Please give a phone number or an email so we can reach you.");
			setStatus("error");
			return;
		}
		setStatus("sending");
		setError("");
		try {
			const res = await fetch("/api/enquiry", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify(data),
			});
			const body = await res.json().catch(() => ({}));
			if (!res.ok) throw new Error(body.error || "Something went wrong.");
			form.reset();
			setStatus("done");
		} catch (err) {
			setError(err.message || "Something went wrong. Please try again.");
			setStatus("error");
		}
	}

	if (status === "done") {
		return (
			<div className="lp-form lp-form-done" role="status">
				<span className="lp-card-icon" aria-hidden="true">
					✅
				</span>
				<h2>Thanks, we&apos;ve got your request.</h2>
				<p>We&apos;ll contact you shortly to schedule your demo.</p>
			</div>
		);
	}

	return (
		<form className="lp-form" onSubmit={onSubmit}>
			<div className="lp-field">
				<label htmlFor="name">Full name *</label>
				<input id="name" name="name" required maxLength={100} autoComplete="name" />
			</div>
			<div className="lp-field-row">
				<div className="lp-field">
					<label htmlFor="phone">Phone</label>
					<input
						id="phone"
						name="phone"
						type="tel"
						maxLength={20}
						autoComplete="tel"
						placeholder="+91"
					/>
				</div>
				<div className="lp-field">
					<label htmlFor="email">Email</label>
					<input
						id="email"
						name="email"
						type="email"
						maxLength={150}
						autoComplete="email"
					/>
				</div>
			</div>
			<div className="lp-field-row">
				<div className="lp-field">
					<label htmlFor="role">I am a *</label>
					<select id="role" name="role" required defaultValue="">
						<option value="" disabled>
							Choose one
						</option>
						{ROLES.map((r) => (
							<option key={r}>{r}</option>
						))}
					</select>
				</div>
				<div className="lp-field">
					<label htmlFor="state">State</label>
					<select id="state" name="state" defaultValue="">
						<option value="">Choose one</option>
						{STATES.map((s) => (
							<option key={s}>{s}</option>
						))}
					</select>
				</div>
			</div>
			<div className="lp-field">
				<label htmlFor="organisation">Organisation / FPO name</label>
				<input id="organisation" name="organisation" maxLength={150} />
			</div>
			<div className="lp-field">
				<label htmlFor="message">What would you like to see?</label>
				<textarea
					id="message"
					name="message"
					rows={4}
					maxLength={1500}
					placeholder="Crops, mandis, quantities, or anything else"
				/>
			</div>

			{status === "error" && (
				<p className="lp-form-error" role="alert">
					{error}
				</p>
			)}

			<button type="submit" className="lp-btn lp-form-submit" disabled={status === "sending"}>
				{status === "sending" ? "Sending…" : "Request a demo →"}
			</button>
			<p className="lp-fine">
				We only use these details to contact you about a demo.
			</p>
		</form>
	);
}
