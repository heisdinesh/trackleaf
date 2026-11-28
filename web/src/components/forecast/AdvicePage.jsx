"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import AdviceCard from "@/components/forecast/AdviceCard";
import ForecastTable from "@/components/forecast/ForecastTable";
import PriceChart from "@/components/forecast/PriceChart";
import DistrictAdvice, {
	MandiList,
} from "@/components/forecast/DistrictAdvice";
import TrackRecord from "@/components/forecast/TrackRecord";
import { addDays, cropName } from "@/components/forecast/format";
import {
	getLocation,
	placeFor,
	resolveLocation,
	savedLocation,
} from "@/components/forecast/geo";
import { LanguageSelect, useI18n } from "@/i18n/I18nProvider";
import {
	errorMessage,
	getExplanation,
	getForecast,
	getHistory,
	getDistrictPlan,
	getDistricts,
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

const districtKey = (d) => `${d.state}|${d.district}`;

// The inputs an answer was made for; a shown answer must match the form exactly.
const inputsKey = (crop, district, asOf, qty, harvested, storage = "") =>
	[
		crop,
		district,
		asOf,
		Number(qty),
		harvested && harvested <= asOf ? harvested : "",
		storage,
	].join("|");

// A located district we may switch to: the farmer's own, or a nearby one with data.
const usable = (n) => (n?.district && (n.own || !n.far) ? n.district : null);

const placeOk = (p) =>
	p.status === "ok" &&
	(p.near.own || (p.near.district && !p.near.far && !p.near.yours));

function placeMessage(t, p, crop) {
	if (p.status !== "ok") return t(`loc.${p.status}`);
	const n = p.near;
	if (n.own) return t("loc.yourDistrict", { district: n.district.district });
	if (!n.district) return t("loc.noDataNoNearest", { yours: n.yours, crop });
	const vars = {
		crop,
		district: n.district.district,
		km: n.km,
		yours: n.yours,
	};
	if (n.yours) return t("loc.noDataInYours", vars);
	return t(n.far ? "loc.far" : "loc.nearest", vars);
}

// The whole advice page. `withShelfLife` (the /shelf-life route) lets the shelf-life model decide
// whether holding is safe and how fast produce spoils while held; "/" is the standard page.
export default function AdvicePage({ withShelfLife = false }) {
	const { t, aiLanguage, date: formatDate } = useI18n();
	const [meta, setMeta] = useState(null);
	const [crop, setCrop] = useState("");
	const [districts, setDistricts] = useState([]);
	const [district, setDistrict] = useState("");
	const [date, setDate] = useState("");
	const [quantity, setQuantity] = useState(10);
	const [storage, setStorage] = useState("shed"); // shelf-life page only
	const storageRef = useRef("shed");
	useEffect(() => {
		storageRef.current = storage;
	}, [storage]);
	// Harvest date ("" = harvested today). run() reads it through a ref so every caller uses it.
	const [harvested, setHarvested] = useState("");
	const harvestedRef = useRef("");
	useEffect(() => {
		harvestedRef.current = harvested;
	}, [harvested]);
	const [status, setStatus] = useState({ loading: true });
	const [plan, setPlan] = useState(null);
	const [focus, setFocus] = useState(null);
	const [detail, setDetail] = useState(null);
	const [devMode, setDevMode] = useState(false);
	const [ai, setAi] = useState(null);
	// Result of "use my location": { status: "locating" | "ok" | "denied" | "unavailable", near }
	const [place, setPlace] = useState(null);
	const [loc, setLoc] = useState(null); // { lat, lon, found }: kept on this device only
	const manualDistrict = useRef(false); // the farmer chose a district: location must not override
	// Callbacks below are stable, so they read the current translator through a ref.
	const tRef = useRef(t);
	const aiSeq = useRef(0);
	const detailSeq = useRef(0);
	const lastExplain = useRef(null);

	useEffect(() => {
		tRef.current = t;
	}, [t]);

	useEffect(() => {
		setDevMode(localStorage.getItem("devMode") === "1");
	}, []);

	function toggleDevMode() {
		setDevMode((on) => {
			localStorage.setItem("devMode", on ? "0" : "1");
			return !on;
		});
	}

	// Gemini is slower than the forecast, so it loads separately and never blocks the page.
	// Only the latest request may update the card (language or mandi can change mid-flight).
	const loadExplanation = useCallback((q, language) => {
		const id = ++aiSeq.current;
		lastExplain.current = { q, language };
		setAi({ loading: true });
		getExplanation({ ...q, quantity: q.qty, language })
			.then((data) => id === aiSeq.current && setAi({ data }))
			.catch(
				(err) =>
					id === aiSeq.current &&
					setAi({ error: errorMessage(err, tRef.current) })
			);
	}, []);

	// Per-mandi details (chart, tables, track record) for the mandi in focus.
	const loadDetail = useCallback(async (q) => {
		const id = ++detailSeq.current;
		setDetail((d) => ({ ...d, loading: true }));
		try {
			const [rec, fc30, hist] = await Promise.all([
				getRecommendation({ ...q, quantity: q.qty }),
				getForecast({ ...q, horizon: 30 }),
				getHistory({
					...q,
					start: addDays(q.asOf, -90),
					end: addDays(q.asOf, 35),
				}),
			]);
			if (id === detailSeq.current)
				setDetail({
					rec,
					forecasts: [rec.forecast, fc30],
					history: hist.prices,
					query: q,
				});
		} catch (err) {
			if (id === detailSeq.current)
				setDetail({ error: errorMessage(err, tRef.current) });
		}
	}, []);

	const run = useCallback(
		async ({ commodity, key, asOf, qty }) => {
			const [state, name] = key.split("|");
			setStatus({ loading: true });
			try {
				const p = await getDistrictPlan({
					commodity,
					state,
					district: name,
					asOf,
					quantity: qty,
					harvested:
						harvestedRef.current && harvestedRef.current <= asOf
							? harvestedRef.current
							: undefined,
					...(withShelfLife
						? { shelfLife: true, storage: storageRef.current }
						: {}),
				});
				setPlan({
					...p,
					inputs: inputsKey(
						commodity,
						key,
						asOf,
						qty,
						harvestedRef.current,
						withShelfLife ? storageRef.current : ""
					),
				});
				setFocus(p.market);
				setStatus({});
			} catch (err) {
				setStatus({ error: errorMessage(err, tRef.current) });
			}
		},
		[withShelfLife]
	);

	// Details and Gemini's note are only shown in dev mode, so only fetched there.
	const focusQuery = useMemo(
		() =>
			plan && focus && plan.action !== "NO_RECENT_PRICE"
				? {
						commodity: plan.commodity,
						state: plan.state,
						market: focus,
						asOf: plan.as_of,
						qty: plan.quantity_quintals,
					}
				: null,
		[plan, focus]
	);
	useEffect(() => {
		if (devMode && focusQuery) loadDetail(focusQuery);
	}, [devMode, focusQuery, loadDetail]);
	useEffect(() => {
		if (!devMode || !focusQuery) return;
		const last = lastExplain.current;
		if (last && last.q === focusQuery && last.language === aiLanguage)
			return;
		loadExplanation(focusQuery, aiLanguage);
	}, [devMode, focusQuery, aiLanguage, loadExplanation]);

	// Load form options. Nothing is chosen for the farmer except their location (and harvest =
	// today); demo links with ?crop=... still open straight on an answer.
	useEffect(() => {
		const params = new URLSearchParams(window.location.search);
		getMeta()
			.then(async (m) => {
				setMeta(m);
				const asOf = params.get("date") || m.data_end;
				const qty = Number(params.get("qty")) || 10;
				const harvest = params.get("harvested") || "";
				harvestedRef.current = harvest;
				setHarvested(harvest);
				setDate(asOf);
				setQuantity(qty);
				const commodity = params.get("crop");
				const fixedDistrict =
					params.get("district") || params.get("market");
				if (commodity) {
					const list = await getDistricts(commodity);
					const st = params.get("state");
					const hit =
						list.find(
							(d) =>
								d.district === params.get("district") &&
								(!st || d.state === st)
						) ||
						// old links used ?market=
						list.find(
							(d) =>
								d.markets.includes(params.get("market")) &&
								(!st || d.state === st)
						);
					setCrop(commodity);
					setDistricts(list);
					if (hit) {
						manualDistrict.current = true;
						setDistrict(districtKey(hit));
						run({ commodity, key: districtKey(hit), asOf, qty });
					} else setStatus({});
				} else setStatus({});

				// Location is the one automatic input: last known position at once, then a fresh one.
				if (fixedDistrict) return;
				const saved = savedLocation();
				if (saved) setLoc(saved);
				else setPlace({ status: "locating" });
				getLocation()
					.then(resolveLocation)
					.then(setLoc)
					.catch((reason) => {
						if (!saved)
							setPlace({
								status:
									reason === "denied"
										? "denied"
										: "unavailable",
							});
					});
			})
			.catch((err) =>
				setStatus({ error: errorMessage(err, tRef.current) })
			);
	}, [run]);

	// Fill the district from the farmer's location (unless they picked one themselves).
	useEffect(() => {
		if (!loc || manualDistrict.current) return;
		if (!districts.length) {
			// No crop yet: just say where they are.
			setPlace(
				loc.found
					? {
							status: "ok",
							near: {
								own: true,
								km: 0,
								district: { district: loc.found.district },
							},
						}
					: null
			);
			return;
		}
		const near = placeFor(districts, loc);
		setPlace(near ? { status: "ok", near } : { status: "unavailable" });
		if (usable(near)) setDistrict(districtKey(usable(near)));
	}, [loc, districts]);

	async function changeCrop(next) {
		setCrop(next);
		setDistrict("");
		setDistricts([]);
		try {
			const list = await getDistricts(next);
			// Keep a district the farmer picked if it has this crop; otherwise location decides.
			const same = list.find((d) => districtKey(d) === district);
			if (manualDistrict.current || !loc)
				setDistrict(same ? districtKey(same) : "");
			setDistricts(list);
		} catch (err) {
			setStatus({ error: errorMessage(err, t) });
		}
	}

	async function locateFarmer() {
		setPlace({ status: "locating" });
		try {
			const fresh = await resolveLocation(await getLocation());
			manualDistrict.current = false;
			setLoc(fresh);
			const near = districts.length && placeFor(districts, fresh);
			if (usable(near) && crop && date && quantity > 0)
				run({
					commodity: crop,
					key: districtKey(usable(near)),
					asOf: date,
					qty: Number(quantity),
				});
		} catch (reason) {
			setPlace({
				status: reason === "denied" ? "denied" : "unavailable",
			});
		}
	}

	// Changing any input hides the previous answer until the new one is requested.
	const formInputs = inputsKey(
		crop,
		district,
		date,
		quantity,
		harvested,
		withShelfLife ? storage : ""
	);

	const byState = useMemo(() => {
		const groups = {};
		districts.forEach((d) => {
			(groups[d.state] ||= []).push(d);
		});
		return Object.entries(groups).sort(([a], [b]) => a.localeCompare(b));
	}, [districts]);

	const canSubmit = Boolean(
		crop && district && date && quantity > 0 && !status.loading
	);

	function handleSubmit(event) {
		event.preventDefault();
		if (!canSubmit) return;
		const [state, name] = district.split("|");
		const params = new URLSearchParams({
			crop,
			state,
			district: name,
			date,
			qty: String(quantity),
			...(harvested ? { harvested } : {}),
		});
		window.history.replaceState(null, "", `?${params}`);
		run({
			commodity: crop,
			key: district,
			asOf: date,
			qty: Number(quantity),
		});
	}

	const q = detail?.query;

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
						{withShelfLife && (
							<p className="mode-badge">
								<span aria-hidden="true">🧺</span>{" "}
								{t("shelf.badge")} ·{" "}
								<a
									href="/advice"
									onClick={(e) => {
										e.preventDefault();
										window.location.href = `/advice${window.location.search}`;
									}}
								>
									{t("shelf.backLink")}
								</a>
							</p>
						)}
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
								<div className="label-row">
									<label htmlFor="district">
										{t("form.district")}{" "}
										<span className="required">*</span>
									</label>
									<button
										type="button"
										className="locate-button"
										onClick={locateFarmer}
										disabled={
											!districts.length ||
											place?.status === "locating"
										}
									>
										<span aria-hidden="true">📍</span>{" "}
										{place?.status === "locating"
											? t("loc.locating")
											: t("loc.use")}
									</button>
								</div>
								<div className="input-wrap select-wrap">
									<span className="input-icon">
										<Icon name="pin" size={18} />
									</span>
									<select
										id="district"
										value={district}
										onChange={(e) => {
											manualDistrict.current = true;
											setDistrict(e.target.value);
											setPlace(null);
										}}
										required
										disabled={!districts.length}
									>
										<option value="" disabled>
											{crop
												? t("form.districtLoading")
												: t("form.mandiNeedsCrop")}
										</option>
										{byState.map(([state, list]) => (
											<optgroup key={state} label={state}>
												{list.map((d) => (
													<option
														key={districtKey(d)}
														value={districtKey(d)}
													>
														{t(
															"form.districtOption",
															{
																district:
																	d.district,
																n: d.markets
																	.length,
															}
														)}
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
								{place && place.status !== "locating" && (
									<p
										className={`field-hint ${placeOk(place) ? "loc-ok" : "loc-warn"}`}
										role="status"
									>
										{placeMessage(
											t,
											place,
											cropName(t, crop)
										)}
									</p>
								)}
							</div>

							{devMode && (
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
											onChange={(e) => {
												setDate(e.target.value);
												if (harvested > e.target.value)
													setHarvested(
														e.target.value
													);
											}}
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
							)}

							<div className="field-group">
								<label htmlFor="harvested">
									{t("form.harvested")}
								</label>
								<div className="input-wrap date-wrap">
									<span className="input-icon">
										<Icon name="leaf" size={18} />
									</span>
									<input
										id="harvested"
										type="date"
										value={harvested || date}
										max={date}
										onChange={(e) =>
											setHarvested(
												e.target.value === date
													? ""
													: e.target.value
											)
										}
									/>
								</div>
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

							{withShelfLife && (
								<div className="field-group">
									<label htmlFor="storage">
										{t("form.storage")}
									</label>
									<div className="input-wrap select-wrap">
										<span className="input-icon">
											<Icon name="leaf" size={18} />
										</span>
										<select
											id="storage"
											value={storage}
											onChange={(e) =>
												setStorage(e.target.value)
											}
										>
											{["shed", "open", "cold_room"].map(
												(k) => (
													<option key={k} value={k}>
														{t(`storage.${k}`)}
													</option>
												)
											)}
										</select>
										<span
											className="select-chevron"
											aria-hidden="true"
										>
											⌄
										</span>
									</div>
								</div>
							)}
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

				{plan && plan.inputs === formInputs && (
					<div
						className={`results ${status.loading ? "is-stale" : ""}`}
					>
						{!devMode ? (
							<DistrictAdvice plan={plan} />
						) : (
							<>
								<section
									className="result-card"
									aria-label={t("district.devAria")}
								>
									<h2>
										{t(`district.headline.${plan.action}`, {
											market: plan.market,
										})}
									</h2>
									<p className="card-sub">
										{t("district.devSub", {
											district: plan.district,
										})}
									</p>
									<MandiList
										plan={plan}
										focus={focus}
										onFocus={setFocus}
										detailed
									/>
								</section>

								{detail?.error && (
									<p className="error-text">{detail.error}</p>
								)}
								{detail?.rec && (
									<div
										className={
											detail.loading ? "is-stale" : ""
										}
									>
										<h3 className="detail-heading">
											{t("district.detailsFor", {
												market: detail.rec.market,
											})}
										</h3>
										<AdviceCard rec={detail.rec} ai={ai} />

										<section
											className="result-card"
											aria-label={t(
												"result.forecastAria"
											)}
										>
											<h2>
												{t("result.priceAt", {
													crop: cropName(
														t,
														q.commodity
													),
													market: detail.rec.market,
												})}
											</h2>
											<p className="card-sub">
												{t("result.priceSub")}
											</p>
											<PriceChart
												history={detail.history}
												asOf={detail.rec.as_of}
												priceToday={
													detail.rec.price_today
												}
												forecasts={detail.forecasts}
											/>
											<ForecastTable
												forecasts={detail.forecasts}
											/>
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
												market={detail.rec.market}
												state={detail.rec.state}
											/>
										</section>
									</div>
								)}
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
