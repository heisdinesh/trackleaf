import { useI18n } from "@/i18n/I18nProvider";
import { cropName, formatRs } from "./format";
import RiskNote from "./RiskNote";

const HEAD = {
	SELL_NOW: { icon: "✅", tone: "sell" },
	HOLD: { icon: "⏳", tone: "hold" },
};

// Every modelled mandi of the district: realistic price today and in 7 days.
export function MandiList({ plan, focus, onFocus, detailed = false }) {
	const { t, date: formatDate } = useI18n();
	return (
		<>
			<table
				className={`data-table mandi-list ${onFocus ? "is-clickable" : ""}`}
			>
				<thead>
					<tr>
						<th>{t("nearby.mandi")}</th>
						<th>{t("district.today")}</th>
						<th>{t("district.in7")}</th>
						{detailed && <th>{t("district.usualGap")}</th>}
						{detailed && <th>{t("district.in30")}</th>}
					</tr>
				</thead>
				<tbody>
					{plan.mandis.map((m) => {
						const fc = m.realistic_forecast;
						const fc30 = m.forecast_30d;
						const chosen =
							plan.action !== "NO_RECENT_PRICE" &&
							m.market === plan.market;
						return (
							<tr
								key={m.market}
								className={`${chosen ? "is-chosen" : ""} ${focus === m.market ? "is-focus" : ""}`}
								onClick={
									onFocus
										? () => onFocus(m.market)
										: undefined
								}
							>
								<td>
									<strong>{m.market}</strong>
									{chosen && (
										<span className="pill">
											{t(`district.pick.${plan.action}`)}
										</span>
									)}
									{m.is_hub && (
										<span className="cell-sub">
											{t("district.hub")}
										</span>
									)}
								</td>
								<td>
									{m.realistic_today !== null ? (
										formatRs(m.realistic_today)
									) : (
										<span className="muted">
											{t("district.noPriceToday")}
										</span>
									)}
									{m.realistic_today !== null &&
										m.last_price !== null &&
										Math.abs(
											m.last_price - m.realistic_today
										) > 1 && (
											<span className="cell-sub">
												{t("district.quoted", {
													price: formatRs(
														m.last_price
													),
												})}
											</span>
										)}
									{m.realistic_today === null &&
										m.last_price_date && (
											<span className="cell-sub">
												{t("district.lastPrice", {
													price: formatRs(
														m.last_price
													),
													date: formatDate(
														m.last_price_date,
														{ short: true }
													),
												})}
											</span>
										)}
								</td>
								<td>
									{fc ? (
										<>
											{formatRs(fc.forecast)}
											<span className="cell-sub">
												{detailed
													? `${formatRs(fc.range_p10_p90[0])}–${formatRs(fc.range_p10_p90[1])}`
													: t(
															"district.afterSpoilage",
															{
																price: formatRs(
																	m.hold_value_expected
																),
															}
														)}
											</span>
										</>
									) : (
										"—"
									)}
								</td>
								{detailed && (
									<td>
										{m.normal_premium_pct === null
											? "—"
											: `${m.normal_premium_pct > 0 ? "+" : ""}${m.normal_premium_pct}%`}
									</td>
								)}
								{detailed && (
									<td>
										{fc30 ? formatRs(fc30.forecast) : "—"}
									</td>
								)}
							</tr>
						);
					})}
				</tbody>
			</table>
			<p className="muted small note">
				{t("district.note", { hub: plan.hub })}
			</p>
		</>
	);
}

// No mandi in the district reported this crop recently (Agmarknet gaps): explain, show the last known
// price and the nearest districts that do have a price this week.
function NoRecentPrice({ plan }) {
	const { t, date: formatDate } = useI18n();
	const crop = cropName(t, plan.commodity);
	const last = plan.last_price;
	const near = plan.nearby_districts || [];
	return (
		<section
			className="result-card simple-card simple-hold"
			aria-label={t("simple.aria")}
		>
			<p className="simple-meta">
				{crop} · {plan.district} · {formatDate(plan.as_of)}
			</p>
			<h2 className="simple-title">
				<span aria-hidden="true">ℹ️</span>{" "}
				{t("district.noPrice.title", { crop, district: plan.district })}
			</h2>
			{last && (
				<p className="simple-reason">
					{t("district.noPrice.last", {
						price: formatRs(last.price),
						market: last.market,
						date: formatDate(last.date),
					})}
				</p>
			)}
			{near.length ? (
				<div className="simple-shelf">
					<strong>{t("district.noPrice.nearby", { crop })}</strong>
					<ul className="plain-list">
						{near.map((d) => (
							<li key={d.district}>
								{t("district.noPrice.nearbyItem", {
									district: d.district,
									price: formatRs(d.price),
									market: d.market,
									date: formatDate(d.date, { short: true }),
									km: d.km ?? "?",
								})}
							</li>
						))}
					</ul>
					<p className="small">{t("district.noPrice.choose")}</p>
				</div>
			) : (
				<p className="simple-caution">
					{t("district.noPrice.none", { crop, state: plan.state })}
				</p>
			)}
			<h3 className="sub-heading">
				{t("district.allMandis", { district: plan.district })}
			</h3>
			<MandiList plan={plan} />
		</section>
	);
}

export default function DistrictAdvice({ plan, focus, onFocus }) {
	const { t, date: formatDate } = useI18n();
	if (plan.action === "NO_RECENT_PRICE") return <NoRecentPrice plan={plan} />;
	const head = HEAD[plan.action];
	const sell = plan.best_sell_today;
	const hold = plan.best_hold;
	const shelf = plan.shelf_life;
	const reason =
		!plan.hold_possible && shelf
			? t("district.reason.shelfShort", {
					days: shelf.remaining_days.toFixed(1),
					market: plan.market,
					district: plan.district,
					price: formatRs(plan.value_per_q),
				})
			: !plan.hold_possible
				? t("district.reason.cannotHold", {
						market: plan.market,
						district: plan.district,
						price: formatRs(plan.value_per_q),
						age: plan.days_since_harvest,
						crop: cropName(t, plan.commodity),
						shelf: plan.shelf_life_days,
					})
				: plan.action === "HOLD"
					? t("district.reason.HOLD", {
							market: plan.market,
							value: formatRs(plan.value_per_q),
							sellPrice: sell ? formatRs(sell.price) : "—",
							sellMarket: sell ? sell.market : "—",
						})
					: t(
							hold
								? "district.reason.SELL_NOW"
								: "district.reason.SELL_NOW_noForecast",
							{
								market: plan.market,
								district: plan.district,
								price: formatRs(plan.value_per_q),
							}
						);
	const o = plan.outcome;

	return (
		<section
			className={`result-card simple-card simple-${head.tone}`}
			aria-label={t("simple.aria")}
		>
			<p className="simple-meta">
				{cropName(t, plan.commodity)} · {plan.district} ·{" "}
				{formatDate(plan.as_of)}
			</p>
			<h2 className="simple-title">
				<span aria-hidden="true">{head.icon}</span>{" "}
				{t(`district.headline.${plan.action}`, { market: plan.market })}
			</h2>
			<p className="simple-reason">{reason}</p>

			<div className="simple-money">
				<span>{t("simple.expect")}</span>
				<strong>{formatRs(plan.expected_total)}</strong>
				<span>
					{t("simple.forQty", { qty: plan.quantity_quintals })}
				</span>
			</div>

			{shelf && (
				<div className="simple-shelf">
					<strong>
						<span aria-hidden="true">🧺</span> {t("shelf.title")}
					</strong>
					<p>
						{t("shelf.days", {
							days: shelf.remaining_days.toFixed(1),
							lo: shelf.remaining_low.toFixed(1),
							hi: shelf.remaining_high.toFixed(1),
							quality: Math.round(shelf.quality_left * 100),
						})}
					</p>
					<p className="small">
						{t("shelf.conditions", {
							pastT: shelf.past.temp_mean,
							pastRH: Math.round(shelf.past.hum_mean),
							nextT: shelf.ahead.temp_mean_7d,
							nextRH: Math.round(shelf.ahead.hum_mean_7d),
							storage: t(`storage.${shelf.storage}`),
						})}{" "}
						{t("shelf.spoilage", {
							pct: (shelf.loss_per_day * 100).toFixed(1),
						})}
					</p>
				</div>
			)}

			{plan.confirm_rate_by_phone && (
				<p className="simple-caution">
					<span aria-hidden="true">📞</span>{" "}
					{t("district.confirm", {
						market: plan.market,
						hub: plan.hub,
					})}
				</p>
			)}

			<RiskNote risk={plan.if_wrong} market={plan.market} />

			{o && (
				<p
					className={`simple-outcome ${o.right ? "is-right" : "is-wrong"}`}
				>
					{o.right
						? t("district.outcome.right")
						: t(`district.outcome.wrong.${o.best_action}`, {
								market: o.best_market,
								total: formatRs(o.regret_total),
							})}
				</p>
			)}

			<h3 className="sub-heading">
				{t("district.allMandis", { district: plan.district })}
			</h3>
			<MandiList plan={plan} focus={focus} onFocus={onFocus} />
		</section>
	);
}
