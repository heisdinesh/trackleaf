import { useI18n } from "@/i18n/I18nProvider";
import { ACTION_TONES, formatRs } from "./format";

// For past dates: compare the advice with what the actual price turned out to be.
// `action` / `nearbyMarket` let the Gemini advice be judged the same way as the rule-based one.
export function judgeOutcome(rec, action = rec.action, nearbyMarket = null) {
	const actual = rec.forecast.actual;
	if (actual === null || actual === undefined) return null;
	const c = rec.assumptions;
	const held = actual * (1 - c.loss_per_day * 7) - c.storage_per_day * 7;
	const options = { SELL_NOW: rec.price_today, HOLD: held };
	if (rec.nearby_net_best !== null) options.SELL_NEARBY = rec.nearby_net_best;
	const best = Object.keys(options).reduce((a, b) =>
		options[a] >= options[b] ? a : b
	);
	const chosen = rec.nearby_quotes.find((q) => q.market === nearbyMarket);
	const got =
		action === "SELL_NEARBY" && chosen
			? chosen.net_after_transport
			: options[action];
	const regret = options[best] - got;
	const right = regret <= 0;
	return { actual, best, regret, right };
}

function Outcome({ rec }) {
	const { t, date: formatDate } = useI18n();
	const o = judgeOutcome(rec);
	if (!o) return null;
	const { actual, best, regret, right } = o;
	return (
		<div className={`outcome ${right ? "outcome-right" : "outcome-wrong"}`}>
			<span className="outcome-icon" aria-hidden="true">
				{right ? "✓" : "!"}
			</span>
			<p>
				<strong>{t("advice.whatHappened")}</strong>{" "}
				{t("advice.actualPrice", {
					date: formatDate(rec.forecast.target_date),
					price: formatRs(actual),
				})}{" "}
				{right
					? t("advice.wasBest")
					: t("advice.wasWrong", {
							action: t(`action.${best}`),
							perQ: t("unit.perQ", { value: formatRs(regret) }),
							total: formatRs(regret * rec.quantity_quintals),
							qty: rec.quantity_quintals,
						})}
			</p>
		</div>
	);
}

function GeminiNote({ ai }) {
	const { t } = useI18n();
	if (!ai || ai.loading)
		return <p className="ai-note muted small">{t("ai.loading")}</p>;
	if (ai.error)
		return (
			<p className="ai-note muted small">
				{t("ai.unavailable", { error: ai.error })}
			</p>
		);
	const g = ai.data;
	return (
		<div className="ai-note">
			<p>
				<strong>
					{t("ai.says", { action: t(`action.${g.action}`) })}
				</strong>
				{g.action === "SELL_NEARBY" && ` (${g.nearby_market})`} ·{" "}
				{g.agrees_with_system ? t("ai.agrees") : t("ai.disagrees")} ·{" "}
				{t("ai.confidence", { level: g.confidence })} · {g.model}
			</p>
			<p>{g.reason}</p>
			{g.caution && <p>⚠️ {g.caution}</p>}
		</div>
	);
}

export default function AdviceCard({ rec, ai }) {
	const { t, date: formatDate } = useI18n();
	const fc = rec.forecast;
	return (
		<section
			className="result-card advice-card"
			aria-label={t("simple.aria")}
		>
			<div className="advice-top">
				<span
					className={`action-badge action-${ACTION_TONES[rec.action]}`}
				>
					{t(`action.${rec.action}`)}
				</span>
				<span className="advice-meta">
					{rec.market}, {rec.state} · {formatDate(rec.as_of)}
				</span>
			</div>
			<p className="advice-text">{rec.advice}</p>
			<div className="stat-row">
				<div className="stat">
					<span className="stat-label">{t("advice.priceToday")}</span>
					<span className="stat-value">
						{formatRs(rec.price_today)}
					</span>
					<span className="stat-sub">{t("advice.perQuintal")}</span>
				</div>
				<div className="stat">
					<span className="stat-label">{t("advice.expected7")}</span>
					<span className="stat-value">{formatRs(fc.forecast)}</span>
					<span className="stat-sub">
						{t("advice.likely", {
							lo: formatRs(fc.range_p10_p90[0]),
							hi: formatRs(fc.range_p10_p90[1]),
						})}
					</span>
				</div>
				<div className="stat">
					<span className="stat-label">{t("advice.holdWorth")}</span>
					<span className="stat-value">
						{formatRs(rec.hold_value_expected)}
					</span>
					<span className="stat-sub">
						{t("advice.afterSpoilage", {
							pct: Math.round(rec.assumptions.loss_per_day * 700),
						})}
					</span>
				</div>
			</div>
			{rec.if_wrong && rec.if_wrong.loss_total > 0 && (
				<p className="risk-line small">
					{t(`advice.ifWrong.${rec.if_wrong.scenario}`, {
						price: formatRs(rec.if_wrong.bad_case_price),
						perQ: t("unit.perQ", {
							value: formatRs(rec.if_wrong.loss_rs_per_q),
						}),
						chance:
							rec.if_wrong.chance === null
								? "—"
								: `${Math.round(rec.if_wrong.chance * 100)}%`,
					})}
				</p>
			)}
			<Outcome rec={rec} />
			<GeminiNote ai={ai} />
		</section>
	);
}
