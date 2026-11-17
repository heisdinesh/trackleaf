import { useI18n } from "@/i18n/I18nProvider";
import { judgeOutcome } from "./AdviceCard";
import { cropName, formatRs } from "./format";

// Titles are `simple.headline.<ACTION>` in the i18n messages.
const HEADLINES = {
	SELL_NOW: { icon: "✅", tone: "sell" },
	HOLD: { icon: "⏳", tone: "hold" },
	SELL_NEARBY: { icon: "🚚", tone: "nearby" },
};

function bestNearby(rec) {
	const quotes = rec.nearby_quotes || [];
	return quotes.reduce(
		(best, q) =>
			q.net_after_transport > (best?.net_after_transport ?? -Infinity)
				? q
				: best,
		null
	);
}

// Used when Gemini is not configured or fails.
function templateAdvice(t, rec, crop) {
	const qty = rec.quantity_quintals;
	const today = rec.price_today;
	const nearby = bestNearby(rec);
	if (rec.action === "HOLD") {
		return {
			action: "HOLD",
			reason: t("simple.hold.reason", {
				crop,
				gain: formatRs((rec.hold_value_expected - today) * qty),
			}),
			total: rec.hold_value_expected * qty,
			caution: t("simple.hold.caution"),
		};
	}
	if (rec.action === "SELL_NEARBY" && nearby) {
		return {
			action: "SELL_NEARBY",
			nearbyMarket: nearby.market,
			reason: t("simple.nearby.reason", {
				nearby: nearby.market,
				price: formatRs(nearby.reported_price),
				gain: formatRs((nearby.net_after_transport - today) * qty),
				market: rec.market,
			}),
			total: nearby.net_after_transport * qty,
			caution: t("simple.nearby.caution", { nearby: nearby.market }),
		};
	}
	return {
		action: "SELL_NOW",
		reason: t("simple.sellNow.reason", { price: formatRs(today) }),
		total: today * qty,
		caution: "",
	};
}

function nextWeekText(t, rec) {
	const [lo, hi] = rec.forecast.range_p10_p90;
	const today = rec.price_today;
	if (lo < today * 0.95 && hi > today * 1.05) return t("simple.trend.unsure");
	if (lo >= today * 0.95) return t("simple.trend.up");
	return t("simple.trend.down");
}

export default function SimpleAdvice({ rec, commodity, ai }) {
	const { t, date: formatDate } = useI18n();
	const crop = cropName(t, commodity);
	const qty = rec.quantity_quintals;
	const [lo, hi] = rec.forecast.range_p10_p90;

	if (ai?.loading) {
		return (
			<section
				className="result-card simple-card simple-loading"
				aria-label={t("simple.aria")}
				aria-busy="true"
			>
				<p className="simple-meta">
					{crop} · {rec.market} · {formatDate(rec.as_of)}
				</p>
				<h2 className="simple-title">{t("simple.loadingTitle")}</h2>
				<p className="simple-reason muted">{t("simple.loadingText")}</p>
			</section>
		);
	}

	const g = ai?.data;
	const advice = g
		? {
				action: g.action,
				nearbyMarket: g.nearby_market,
				headline: g.headline,
				reason: g.reason,
				total: g.expected_total_rs,
				caution: g.caution,
				confidence: g.confidence,
			}
		: templateAdvice(t, rec, crop);
	const head = HEADLINES[advice.action];
	const outcome = judgeOutcome(rec, advice.action, advice.nearbyMarket);

	return (
		<section
			className={`result-card simple-card simple-${head.tone}`}
			aria-label={t("simple.aria")}
		>
			<p className="simple-meta">
				{crop} · {rec.market} · {formatDate(rec.as_of)}
			</p>
			<h2 className="simple-title">
				<span aria-hidden="true">{head.icon}</span>{" "}
				{advice.headline || t(`simple.headline.${advice.action}`)}
			</h2>
			<p className="simple-reason">{advice.reason}</p>

			<div className="simple-money">
				<span>{t("simple.expect")}</span>
				<strong>{formatRs(advice.total)}</strong>
				<span>
					{t("simple.forQty", { qty })}
					{advice.confidence && (
						<> · {t(`simple.confidence.${advice.confidence}`)}</>
					)}
				</span>
			</div>

			{advice.caution && (
				<p className="simple-caution">
					<span aria-hidden="true">⚠️</span> {advice.caution}
				</p>
			)}

			<div className="simple-facts">
				<div>
					<span>{t("simple.priceToday")}</span>
					<strong>{formatRs(rec.price_today)}</strong>
					<small>
						{t("simple.perQuintalAt", { market: rec.market })}
					</small>
				</div>
				<div>
					<span>{t("simple.next7")}</span>
					<strong>{nextWeekText(t, rec)}</strong>
					<small>
						{t("simple.likelyRange", {
							lo: formatRs(lo),
							hi: formatRs(hi),
						})}
					</small>
				</div>
			</div>

			{outcome && (
				<p
					className={`simple-outcome ${outcome.right ? "is-right" : "is-wrong"}`}
				>
					{outcome.right
						? t("simple.outcome.right", {
								market: rec.market,
								price: formatRs(outcome.actual),
							})
						: t("simple.outcome.wrong", {
								total: formatRs(outcome.regret * qty),
							})}
				</p>
			)}
			{g && <p className="simple-source">{t("simple.aiSource")}</p>}
		</section>
	);
}
