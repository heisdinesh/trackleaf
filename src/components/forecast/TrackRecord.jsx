"use client";

import { useEffect, useRef, useState } from "react";
import {
	errorMessage,
	getBacktest,
	getEvaluation,
} from "@/services/forecastService";
import { useI18n } from "@/i18n/I18nProvider";
import { formatPct, formatRs } from "./format";

function Verdict({ s }) {
	const { t } = useI18n();
	if (!s?.n) return <span className="muted">{t("track.notEnough")}</span>;
	if (s.beats_naive && s.beats_same_week_last_year)
		return (
			<span className="verdict verdict-good">{t("track.beatsBoth")}</span>
		);
	if (s.beats_same_week_last_year)
		return (
			<span className="verdict verdict-warn">
				{t("track.losesNaive")}
			</span>
		);
	if (s.beats_naive)
		return (
			<span className="verdict verdict-warn">
				{t("track.losesLastYear")}
			</span>
		);
	return <span className="verdict verdict-bad">{t("track.losesBoth")}</span>;
}

export default function TrackRecord({ commodity, market, state }) {
	const { t, date: formatDate } = useI18n();
	const tRef = useRef(t);
	const [result, setResult] = useState({ loading: true });

	useEffect(() => {
		tRef.current = t;
	}, [t]);

	useEffect(() => {
		let alive = true;
		setResult({ loading: true });
		Promise.all([
			getEvaluation({ commodity, market, state }),
			getBacktest({ commodity, market, state }),
		])
			.then(([ev, bt]) => alive && setResult({ ev, bt }))
			.catch(
				(err) =>
					alive &&
					setResult({ error: errorMessage(err, tRef.current) })
			);
		return () => {
			alive = false;
		};
	}, [commodity, market, state]);

	if (result.loading)
		return <p className="muted small">{t("track.loading", { market })}</p>;
	if (result.error) return <p className="error-text">{result.error}</p>;

	const { ev, bt } = result;
	const rows = Object.entries(ev.horizons).map(([h, v]) => ({
		h,
		s: v.holdout_this_market,
	}));
	const whole = bt.whole_backtest;
	const hs = whole.hold_vs_sell_now;
	const ups = bt.spikes.filter((s) => s.direction === "up");
	const missedUps = ups.filter(
		(s) => s.hold_vs_sell_now.decision_correct_pct < 0.3
	);
	const perQ = (v) => t("unit.perQ", { value: formatRs(v) });

	return (
		<>
			<p className="small">
				{t("track.intro", {
					period: ev.holdout_period.replace(
						"origins",
						"forecasts made"
					),
				})}
			</p>
			<table className="data-table">
				<thead>
					<tr>
						<th>{t("table.horizon")}</th>
						<th>{t("table.ourModel")}</th>
						<th>{t("table.naive")}</th>
						<th>{t("table.lastYear")}</th>
						<th>{t("table.verdict")}</th>
					</tr>
				</thead>
				<tbody>
					{rows.map(({ h, s }) => (
						<tr key={h}>
							<td>
								{t("table.days", { n: h })}
								<span className="cell-sub">
									{t("table.nForecasts", { n: s.n })}
								</span>
							</td>
							<td>
								<strong>{formatPct(s.wape_model)}</strong>
							</td>
							<td>{formatPct(s.wape_naive_today)}</td>
							<td>{formatPct(s.wape_same_week_last_year)}</td>
							<td>
								<Verdict s={s} />
							</td>
						</tr>
					))}
				</tbody>
			</table>

			<h3 className="sub-heading">{t("track.pastHeading")}</h3>
			<ul className="fact-list">
				<li>
					{t("track.fact.whole", {
						days: whole.days,
						pct: (
							<strong>
								{formatPct(whole.advice_was_best_pct, 0)}
							</strong>
						),
						loss: (
							<strong>{perQ(whole.avg_regret_rs_per_q)}</strong>
						),
						sellLoss: perQ(whole.avg_regret_if_always_sell_now),
					})}
				</li>
				<li>
					{t("track.fact.forecast", {
						pct: formatPct(hs.decision_correct_pct, 0),
						loss: perQ(hs.avg_regret_rs_per_q),
						neverLoss: perQ(hs.avg_regret_if_never_hold),
					})}
				</li>
				{ups.length > 0 && (
					<li>
						{t("track.fact.spikes", {
							count: (
								<strong>
									{t("track.fact.spikeCount", {
										missed: missedUps.length,
										total: ups.length,
									})}
								</strong>
							),
						})}
					</li>
				)}
				{whole.worst_regret_rs_per_q > 0 && (
					<li>
						{t("track.fact.worst", {
							date: formatDate(whole.worst_regret_date),
							loss: (
								<strong>
									{perQ(whole.worst_regret_rs_per_q)}
								</strong>
							),
						})}
					</li>
				)}
			</ul>

			<details className="table-view">
				<summary>
					{t("track.allSpikes", { n: bt.spikes.length })}
				</summary>
				<table className="data-table">
					<thead>
						<tr>
							<th>{t("track.window")}</th>
							<th>{t("track.move")}</th>
							<th>{t("track.adviceBest")}</th>
							<th>{t("track.avgLoss")}</th>
							<th>{t("track.worst")}</th>
						</tr>
					</thead>
					<tbody>
						{bt.spikes.map((s) => (
							<tr key={s.start}>
								<td>
									{formatDate(s.start)} – {formatDate(s.end)}
								</td>
								<td>
									{t("track.upTo", {
										arrow: s.direction === "up" ? "▲" : "▼",
										pct: s.max_move_pct,
									})}
								</td>
								<td>{formatPct(s.advice_was_best_pct, 0)}</td>
								<td>{perQ(s.avg_regret_rs_per_q)}</td>
								<td>{perQ(s.worst_regret_rs_per_q)}</td>
							</tr>
						))}
					</tbody>
				</table>
			</details>
		</>
	);
}
