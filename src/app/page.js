"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import AdviceCard from "@/components/forecast/AdviceCard";
import ForecastTable from "@/components/forecast/ForecastTable";
import NearbyMandis from "@/components/forecast/NearbyMandis";
import PriceChart from "@/components/forecast/PriceChart";
import SimpleAdvice from "@/components/forecast/SimpleAdvice";
import TrackRecord from "@/components/forecast/TrackRecord";
import { addDays, cropName } from "@/components/forecast/format";
import { LanguageSelect, useI18n } from "@/i18n/I18nProvider";
import {
	errorMessage,
	getExplanation,
	getForecast,
	getHistory,
	getMarkets,
	getMeta,
	getRecommendation,
} from "@/services/forecastService";

function Icon({ name, size = 20 }) {
	const common = {
		width: size,
		height: size,
		viewBox: "0 0 24 24",
		fill: "none",
		stroke: "currentColor",
		strokeWidth: 1.8,
		strokeLinecap: "round",
		strokeLinejoin: "round",
		"aria-hidden": true,
	};
	if (name === "leaf") {
		return (
			<svg {...common}>
				<path d="M20.5 3.5C11 3.5 5 6.8 5 13a5 5 0 0 0 5 5c6.2 0 9.5-6 10.5-14.5Z" />
				<path d="M3.5 21c2.4-5.3 6.4-8.8 12-11" />
			</svg>
		);
	}
	if (name === "pin") {
		return (
			<svg {...common}>
				<path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z" />
				<circle cx="12" cy="10" r="2.5" />
			</svg>
		);
	}
	if (name === "calendar") {
		return (
			<svg {...common}>
				<rect x="3" y="5" width="18" height="16" rx="2" />
				<path d="M16 3v4M8 3v4M3 10h18" />
			</svg>
		);
	}
	if (name === "scale") {
		return (
			<svg {...common}>
				<path d="M12 3v18M5 7h14M5 7l-3 7a3 3 0 0 0 6 0L5 7Zm14 0-3 7a3 3 0 0 0 6 0l-3-7Z" />
			</svg>
		);
	}
	return (
		<svg {...common}>
			<path d="M12 3v18M3 12h18" />
		</svg>
	);
}

const marketKey = (m) => `${m.state}|${m.market}`;

export default function Home() {
	const { t, aiLanguage, date: formatDate } = useI18n();
	const [meta, setMeta] = useState(null);
	const [crop, setCrop] = useState("");
	const [markets, setMarkets] = useState([]);
	const [mandi, setMandi] = useState("");
	const [date, setDate] = useState("");
	const [quantity, setQuantity] = useState(10);
	const [status, setStatus] = useState({ loading: true });
	const [result, setResult] = useState(null);
	const [devMode, setDevMode] = useState(false);
	const [ai, setAi] = useState(null);
	// Callbacks below are stable, so they read the current translator through a ref.
	const tRef = useRef(t);
	const aiLanguageRef = useRef(aiLanguage);
	const aiSeq = useRef(0);
	const lastExplain = useRef(null);

	useEffect(() => {
		tRef.current = t;
		aiLanguageRef.current = aiLanguage;
	}, [t, aiLanguage]);

	useEffect(() => {
		setDevMode(localStorage.getItem("devMode") === "1");
	}, []);

	// Gemini is slower than the forecast, so it loads separately and never blocks the page.
	// Only the latest request may update the card (language or query can change mid-flight).
	const loadExplanation = useCallback((q, qty, language) => {
		const id = ++aiSeq.current;
		lastExplain.current = { q, qty, language };
		setAi({ loading: true });
		getExplanation({ ...q, quantity: qty, language })
			.then((data) => id === aiSeq.current && setAi({ data }))
			.catch(
				(err) =>
					id === aiSeq.current &&
					setAi({ error: errorMessage(err, tRef.current) })
			);
	}, []);

	// Re-ask Gemini in the new language when the user switches.
	useEffect(() => {
		const last = lastExplain.current;
		if (last && last.language !== aiLanguage)
			loadExplanation(last.q, last.qty, aiLanguage);
	}, [aiLanguage, loadExplanation]);

	function toggleDevMode() {
		setDevMode((on) => {
			localStorage.setItem("devMode", on ? "0" : "1");
			return !on;
		});
	}

	const run = useCallback(
		async ({ commodity, key, asOf, qty }) => {
			const [state, market] = key.split("|");
			const q = { commodity, market, state, asOf };
			setStatus({ loading: true });
			loadExplanation(q, qty, aiLanguageRef.current);
			try {
				const [rec, fc30, hist] = await Promise.all([
					getRecommendation({ ...q, quantity: qty }),
					getForecast({ ...q, horizon: 30 }),
					getHistory({
						...q,
						start: addDays(asOf, -90),
						end: addDays(asOf, 35),
					}),
				]);
				setResult({
					rec,
					forecasts: [rec.forecast, fc30],
					history: hist.prices,
					query: q,
				});
				setStatus({});
			} catch (err) {
				setStatus({ error: errorMessage(err, tRef.current) });
			}
		},
		[loadExplanation]
	);

	// Load form options, then run the crop/mandi/date from the URL (or the defaults).
	useEffect(() => {
		const params = new URLSearchParams(window.location.search);
		getMeta()
			.then(async (m) => {
				setMeta(m);
				const commodity = params.get("crop") || m.default.commodity;
				const asOf = params.get("date") || m.data_end;
				const qty = Number(params.get("qty")) || 10;
				const list = (await getMarkets(commodity)).filter(
					(x) => x.modelled
				);
				const wanted = params.get("market");
				const hit =
					list.find(
						(x) =>
							x.market === wanted &&
							(!params.get("state") ||
								x.state === params.get("state"))
					) ||
					list.find(
						(x) =>
							x.market === m.default.market &&
							x.state === m.default.state
					) ||
					list[0];
				setCrop(commodity);
				setDate(asOf);
				setQuantity(qty);
				setMarkets(list);
				if (!hit)
					return setStatus({
						error: tRef.current("error.noMandis", {
							crop: cropName(tRef.current, commodity),
						}),
					});
				setMandi(marketKey(hit));
				run({ commodity, key: marketKey(hit), asOf, qty });
			})
			.catch((err) =>
				setStatus({ error: errorMessage(err, tRef.current) })
			);
	}, [run]);

	async function changeCrop(next) {
		setCrop(next);
		setMandi("");
		setMarkets([]);
		try {
			const list = (await getMarkets(next)).filter((x) => x.modelled);
			setMarkets(list);
			if (list.length) setMandi(marketKey(list[0]));
		} catch (err) {
			setStatus({ error: errorMessage(err, t) });
		}
	}

	const byState = useMemo(() => {
		const groups = {};
		markets.forEach((m) => {
			(groups[m.state] ||= []).push(m);
		});
		Object.values(groups).forEach((g) =>
			g.sort((a, b) => a.market.localeCompare(b.market))
		);
		return Object.entries(groups).sort(([a], [b]) => a.localeCompare(b));
	}, [markets]);

	const canSubmit = Boolean(
		crop && mandi && date && quantity > 0 && !status.loading
	);

	function handleSubmit(event) {
		event.preventDefault();
		if (!canSubmit) return;
		const [state, market] = mandi.split("|");
		const params = new URLSearchParams({
			crop,
			state,
			market,
			date,
			qty: String(quantity),
		});
		window.history.replaceState(null, "", `?${params}`);
		run({ commodity: crop, key: mandi, asOf: date, qty: Number(quantity) });
	}

	const q = result?.query;

	return (
		<main className="app-shell">
			<div className="top-controls">
				<LanguageSelect />
				<button
					type="button"
					className={`dev-toggle ${devMode ? "is-on" : ""}`}
					role="switch"
					aria-checked={devMode}
					onClick={toggleDevMode}
					title={devMode ? t("dev.onTitle") : t("dev.offTitle")}
				>
					<span className="dev-toggle-track" aria-hidden="true">
						<span className="dev-toggle-knob" />
					</span>
					{t("dev.label")}
				</button>
			</div>
			<div className="page-content">
				<div className="page-heading">
					<div>
						<h1>{t("page.title")}</h1>
						<p className="lede">{t("page.lede")}</p>
					</div>
					<div className="heading-art" aria-hidden="true">
						<div className="sun" />
						<div className="field field-back" />
						<div className="field field-front" />
						<div className="art-stem">
							<i />
							<i />
							<i />
						</div>
					</div>
				</div>

				<section className="form-card" aria-label={t("form.aria")}>
					<form onSubmit={handleSubmit}>
						<div className="form-grid">
							<div className="field-group">
								<label htmlFor="crop">
									{t("form.crop")}{" "}
									<span className="required">*</span>
								</label>
								<div className="input-wrap select-wrap">
									<span className="input-icon">
										<Icon name="leaf" size={18} />
									</span>
									<select
										id="crop"
										value={crop}
										onChange={(e) =>
											changeCrop(e.target.value)
										}
										required
										disabled={!meta}
									>
										<option value="" disabled>
											{t("form.cropPlaceholder")}
										</option>
										{meta?.commodities.map((c) => (
											<option key={c} value={c}>
												{cropName(t, c)}
											</option>
										))}
									</select>
									<span
										className="select-chevron"
										aria-hidden="true"
									>
										⌄
									</span>
								</div>
							</div>

							<div className="field-group">
								<label htmlFor="mandi">
									{t("form.mandi")}{" "}
									<span className="required">*</span>
								</label>
								<div className="input-wrap select-wrap">
									<span className="input-icon">
										<Icon name="pin" size={18} />
									</span>
									<select
										id="mandi"
										value={mandi}
										onChange={(e) =>
											setMandi(e.target.value)
										}
										required
										disabled={!markets.length}
									>
										<option value="" disabled>
											{crop
												? t("form.mandiLoading")
												: t("form.mandiNeedsCrop")}
										</option>
										{byState.map(([state, list]) => (
											<optgroup key={state} label={state}>
												{list.map((m) => (
													<option
														key={marketKey(m)}
														value={marketKey(m)}
													>
														{m.market} ({m.district}
														)
													</option>
												))}
											</optgroup>
										))}
									</select>
									<span
										className="select-chevron"
										aria-hidden="true"
									>
										⌄
									</span>
								</div>
							</div>

							<div className="field-group">
								<label htmlFor="date">
									{t("form.date")}{" "}
									<span className="required">*</span>
								</label>
								<div className="input-wrap date-wrap">
									<span className="input-icon">
										<Icon name="calendar" size={18} />
									</span>
									<input
										id="date"
										type="date"
										value={date}
										min={meta?.first_forecast_date}
										max={meta?.data_end}
										onChange={(e) =>
											setDate(e.target.value)
										}
										required
									/>
								</div>
								{meta && (
									<p className="field-hint">
										{t("form.dateHint", {
											start: formatDate(
												meta.first_forecast_date
											),
											end: formatDate(meta.data_end),
										})}
									</p>
								)}
							</div>

							<div className="field-group">
								<label htmlFor="qty">
									{t("form.qty")}{" "}
									<span className="required">*</span>
								</label>
								<div className="input-wrap">
									<span className="input-icon">
										<Icon name="scale" size={18} />
									</span>
									<input
										id="qty"
										type="number"
										min="1"
										step="1"
										value={quantity}
										onChange={(e) =>
											setQuantity(e.target.value)
										}
										required
									/>
								</div>
							</div>
						</div>

						<div className="form-footer">
							<button
								className="submit-button"
								type="submit"
								disabled={!canSubmit}
							>
								{status.loading ? (
									t("form.submitting")
								) : (
									<>
										{t("form.submit")}{" "}
										<span aria-hidden="true">→</span>
									</>
								)}
							</button>
						</div>
						{status.error && (
							<p className="error-text" role="alert">
								{status.error}
							</p>
						)}
					</form>
				</section>

				{result && (
					<div
						className={`results ${status.loading ? "is-stale" : ""}`}
					>
						{!devMode ? (
							<SimpleAdvice
								ai={ai}
								rec={result.rec}
								commodity={q.commodity}
							/>
						) : (
							<>
								<AdviceCard rec={result.rec} ai={ai} />

								<section
									className="result-card"
									aria-label={t("result.forecastAria")}
								>
									<h2>
										{t("result.priceAt", {
											crop: cropName(t, q.commodity),
											market: result.rec.market,
										})}
									</h2>
									<p className="card-sub">
										{t("result.priceSub")}
									</p>
									<PriceChart
										history={result.history}
										asOf={result.rec.as_of}
										priceToday={result.rec.price_today}
										forecasts={result.forecasts}
									/>
									<ForecastTable
										forecasts={result.forecasts}
									/>
								</section>

								<section
									className="result-card"
									aria-label={t("result.nearbyAria")}
								>
									<h2>{t("result.nearbyTitle")}</h2>
									<p className="card-sub">
										{t("result.nearbySub", {
											market: result.rec.market,
										})}
									</p>
									<NearbyMandis rec={result.rec} />
								</section>

								<section
									className="result-card"
									aria-label={t("result.trustAria")}
								>
									<h2>{t("result.trustTitle")}</h2>
									<p className="card-sub">
										{t("result.trustSub")}
									</p>
									<TrackRecord
										commodity={q.commodity}
										market={result.rec.market}
										state={result.rec.state}
									/>
								</section>
							</>
						)}
					</div>
				)}
			</div>
			<footer className="site-footer">
				<span>{t("footer.copyright")}</span>
				<span>{t("footer.tagline")}</span>
			</footer>
		</main>
	);
}
