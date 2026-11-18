"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useI18n } from "@/i18n/I18nProvider";
import { formatRs } from "./format";

const DAY = 86400000;
const PAD = { top: 16, right: 20, bottom: 30, left: 62 };
const HEIGHT = 280;

const toTime = (d) => new Date(`${d}T00:00:00Z`).getTime();
const toIso = (t) => new Date(t).toISOString().slice(0, 10);

function niceStep(max, ticks = 4) {
	const raw = max / ticks;
	const pow = 10 ** Math.floor(Math.log10(raw));
	const n = raw / pow;
	return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * pow;
}

function path(points) {
	return points
		.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`)
		.join("");
}

/**
 * history:   [{ date, modal_price }]  observed prices (may extend past asOf for past dates)
 * forecasts: [{ horizon_days, target_date, forecast, range_p10_p90 }]
 */
export default function PriceChart({ history, asOf, priceToday, forecasts }) {
	const { t, date: formatDate } = useI18n();
	const wrapRef = useRef(null);
	const [width, setWidth] = useState(720);
	const [hover, setHover] = useState(null);
	const [view, setView] = useState("chart"); // "chart" | "table" (shown in the same space)

	useEffect(() => {
		const el = wrapRef.current;
		if (!el) return undefined;
		const ro = new ResizeObserver(([entry]) =>
			setWidth(Math.max(320, entry.contentRect.width))
		);
		ro.observe(el);
		return () => ro.disconnect();
	}, []);

	const model = useMemo(() => {
		const asOfT = toTime(asOf);
		const before = history.filter((p) => toTime(p.date) <= asOfT);
		const after = history.filter((p) => toTime(p.date) >= asOfT);
		const fc = [...forecasts].sort(
			(a, b) => a.horizon_days - b.horizon_days
		);
		const knots = [
			{ t: asOfT, p50: priceToday, lo: priceToday, hi: priceToday },
			...fc.map((f) => ({
				t: toTime(f.target_date),
				p50: f.forecast,
				lo: f.range_p10_p90[0],
				hi: f.range_p10_p90[1],
				horizon: f.horizon_days,
			})),
		];
		const tMin = history.length
			? toTime(history[0].date)
			: asOfT - 60 * DAY;
		const tMax = Math.max(
			knots[knots.length - 1].t,
			history.length ? toTime(history[history.length - 1].date) : asOfT
		);
		const vMax = Math.max(
			...history.map((p) => p.modal_price),
			...knots.map((k) => k.hi)
		);
		const step = niceStep(vMax * 1.05);
		const yMax = Math.ceil((vMax * 1.05) / step) * step;
		return { asOfT, before, after, knots, tMin, tMax, yMax, step };
	}, [history, asOf, priceToday, forecasts]);

	const innerW = width - PAD.left - PAD.right;
	const innerH = HEIGHT - PAD.top - PAD.bottom;
	const x = (t) =>
		PAD.left + ((t - model.tMin) / (model.tMax - model.tMin || 1)) * innerW;
	const y = (v) => PAD.top + innerH - (v / model.yMax) * innerH;

	const byDate = useMemo(() => {
		const m = new Map();
		history.forEach((p) => m.set(p.date, p.modal_price));
		return m;
	}, [history]);
	const knotByDate = useMemo(() => {
		const m = new Map();
		model.knots.slice(1).forEach((k) => m.set(toIso(k.t), k));
		return m;
	}, [model]);

	const yTicks = [];
	for (let v = 0; v <= model.yMax + 1e-9; v += model.step) yTicks.push(v);
	const spanDays = (model.tMax - model.tMin) / DAY;
	const xTickEvery = spanDays > 150 ? 30 : spanDays > 60 ? 14 : 7;
	const xTicks = [];
	for (let t = model.asOfT; t >= model.tMin; t -= xTickEvery * DAY)
		xTicks.unshift(t);
	for (
		let t = model.asOfT + xTickEvery * DAY;
		t <= model.tMax;
		t += xTickEvery * DAY
	)
		xTicks.push(t);

	const band = [
		...model.knots.map((k) => [x(k.t), y(k.hi)]),
		...[...model.knots].reverse().map((k) => [x(k.t), y(k.lo)]),
	];

	function onMove(event) {
		const rect = event.currentTarget.getBoundingClientRect();
		const px = ((event.clientX - rect.left) / rect.width) * width;
		const t =
			model.tMin + ((px - PAD.left) / innerW) * (model.tMax - model.tMin);
		let snapped = Math.round(t / DAY) * DAY;
		if (snapped < model.tMin || snapped > model.tMax) return setHover(null);
		// Snap to a forecast point when the pointer is within 2 days of one.
		const near = [...knotByDate.values()].find(
			(k) => Math.abs(k.t - snapped) <= 2 * DAY
		);
		if (near) snapped = near.t;
		const iso = toIso(snapped);
		setHover({
			t: snapped,
			date: iso,
			price: byDate.get(iso),
			knot: knotByDate.get(iso),
		});
	}

	const hoverX = hover ? x(hover.t) : 0;
	const tipLeft = hover && hoverX > width - 220;
	const hoverIsAfter = hover && hover.t > model.asOfT;

	// Observed prices, what happened after the selling date, and the forecasts, in date order.
	const tableRows = [
		...history.map((p) => ({
			key: p.date,
			date: p.date,
			kind: toTime(p.date) > model.asOfT ? "is-actual" : "",
			price: formatRs(p.modal_price),
			type:
				toTime(p.date) > model.asOfT
					? t("chart.typeActual")
					: t("chart.typeObserved"),
		})),
		...model.knots.slice(1).map((k) => ({
			key: `f${k.t}`,
			date: toIso(k.t),
			kind: "is-forecast",
			price: `${formatRs(k.p50)} (${formatRs(k.lo)}–${formatRs(k.hi)})`,
			type: t("chart.typeForecast", { h: k.horizon }),
		})),
	].sort(
		(a, b) =>
			a.date.localeCompare(b.date) ||
			(a.kind === "is-forecast") - (b.kind === "is-forecast")
	);

	return (
		<div className="chart-block">
			<div className="chart-head">
				<ul className="chart-legend" aria-label="Legend">
					<li>
						<span className="key key-observed" />
						{t("chart.legendObserved")}
					</li>
					<li>
						<span className="key key-forecast" />
						{t("chart.legendForecast")}
					</li>
					{model.after.length > 1 && (
						<li>
							<span className="key key-actual" />
							{t("chart.legendActual")}
						</li>
					)}
				</ul>
				<div
					className="view-toggle"
					role="group"
					aria-label={t("chart.viewAria")}
				>
					{["chart", "table"].map((v) => (
						<button
							key={v}
							type="button"
							aria-pressed={view === v}
							className={view === v ? "is-on" : ""}
							onClick={() => setView(v)}
						>
							{t(
								v === "chart"
									? "chart.viewChart"
									: "chart.viewTable"
							)}
						</button>
					))}
				</div>
			</div>
			<div className="chart-wrap" ref={wrapRef} hidden={view !== "chart"}>
				<svg
					width={width}
					height={HEIGHT}
					role="img"
					aria-label={t("chart.aria", { date: formatDate(asOf) })}
					onPointerMove={onMove}
					onPointerLeave={() => setHover(null)}
				>
					{yTicks.map((v) => (
						<g key={v}>
							<line
								className="grid"
								x1={PAD.left}
								x2={width - PAD.right}
								y1={y(v)}
								y2={y(v)}
							/>
							<text
								className="axis-label"
								x={PAD.left - 8}
								y={y(v)}
								dy="0.32em"
								textAnchor="end"
							>
								{formatRs(v)}
							</text>
						</g>
					))}
					{xTicks.map((t) => (
						<text
							key={t}
							className="axis-label"
							x={x(t)}
							y={HEIGHT - 8}
							textAnchor="middle"
						>
							{formatDate(toIso(t), { short: true })}
						</text>
					))}

					<line
						className="asof-line"
						x1={x(model.asOfT)}
						x2={x(model.asOfT)}
						y1={PAD.top}
						y2={PAD.top + innerH}
					/>
					<text
						className="asof-label"
						x={x(model.asOfT) - 6}
						y={PAD.top + 10}
						textAnchor="end"
					>
						{t("chart.sellingDate")}
					</text>

					<path className="band" d={`${path(band)}Z`} />
					{model.after.length > 1 && (
						<path
							className="line line-actual"
							d={path(
								model.after.map((p) => [
									x(toTime(p.date)),
									y(p.modal_price),
								])
							)}
						/>
					)}
					<path
						className="line line-observed"
						d={path(
							model.before.map((p) => [
								x(toTime(p.date)),
								y(p.modal_price),
							])
						)}
					/>
					<path
						className="line line-forecast"
						d={path(model.knots.map((k) => [x(k.t), y(k.p50)]))}
					/>
					{model.knots.slice(1).map((k) => (
						<g key={k.t}>
							<circle
								className="dot dot-forecast"
								cx={x(k.t)}
								cy={y(k.p50)}
								r={4.5}
							/>
							<text
								className="end-label"
								x={x(k.t)}
								y={y(k.hi) - 8}
								textAnchor="end"
							>
								{t("chart.pointLabel", {
									h: k.horizon,
									price: formatRs(k.p50),
								})}
							</text>
						</g>
					))}
					<circle
						className="dot dot-observed"
						cx={x(model.asOfT)}
						cy={y(priceToday)}
						r={4.5}
					/>

					{hover && (
						<g pointerEvents="none">
							<line
								className="crosshair"
								x1={hoverX}
								x2={hoverX}
								y1={PAD.top}
								y2={PAD.top + innerH}
							/>
							{hover.price !== undefined && (
								<circle
									className={`dot ${hoverIsAfter ? "dot-actual" : "dot-observed"}`}
									cx={hoverX}
									cy={y(hover.price)}
									r={4.5}
								/>
							)}
							{hover.knot && (
								<circle
									className="dot dot-forecast"
									cx={hoverX}
									cy={y(hover.knot.p50)}
									r={5.5}
								/>
							)}
						</g>
					)}
				</svg>
				{hover && (
					<div
						className="chart-tooltip"
						style={
							tipLeft
								? { right: width - hoverX + 12 }
								: { left: hoverX + 12 }
						}
					>
						<div className="tip-date">{formatDate(hover.date)}</div>
						{hover.price !== undefined && (
							<div className="tip-row">
								<span
									className={`tip-key ${hoverIsAfter ? "key-actual" : "key-observed"}`}
								/>
								<strong>{formatRs(hover.price)}</strong>
								<span>
									{hoverIsAfter
										? t("chart.actualPrice")
										: t("chart.modalPrice")}
								</span>
							</div>
						)}
						{hover.knot && (
							<div className="tip-row">
								<span className="tip-key key-forecast" />
								<strong>{formatRs(hover.knot.p50)}</strong>
								<span>
									{t("chart.forecastTip", {
										h: hover.knot.horizon,
										lo: formatRs(hover.knot.lo),
										hi: formatRs(hover.knot.hi),
									})}
								</span>
							</div>
						)}
						{hover.price === undefined && !hover.knot && (
							<div className="tip-row">
								<span>{t("chart.noPrice")}</span>
							</div>
						)}
					</div>
				)}
			</div>
			{view === "table" && (
				<div className="chart-table" style={{ height: HEIGHT }}>
					<table className="data-table">
						<thead>
							<tr>
								<th>{t("chart.date")}</th>
								<th>{t("chart.modalPriceCol")}</th>
								<th>{t("chart.type")}</th>
							</tr>
						</thead>
						<tbody>
							{tableRows.map((row) => (
								<tr key={row.key} className={row.kind}>
									<td>{formatDate(row.date)}</td>
									<td>{row.price}</td>
									<td>{row.type}</td>
								</tr>
							))}
						</tbody>
					</table>
				</div>
			)}
		</div>
	);
}
