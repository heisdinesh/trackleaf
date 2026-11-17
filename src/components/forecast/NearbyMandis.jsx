import { useI18n } from "@/i18n/I18nProvider";
import { formatRs } from "./format";

export default function NearbyMandis({ rec }) {
	const { t } = useI18n();
	const quotes = rec.nearby_quotes;
	if (!quotes.length) {
		return (
			<p className="muted small">
				{t("nearby.none", { market: rec.market })}
			</p>
		);
	}
	return (
		<>
			<table className="data-table">
				<thead>
					<tr>
						<th>{t("nearby.mandi")}</th>
						<th>{t("nearby.reported")}</th>
						<th>{t("nearby.usualGap", { market: rec.market })}</th>
						<th>{t("nearby.realistic")}</th>
						<th>{t("nearby.net")}</th>
					</tr>
				</thead>
				<tbody>
					{quotes.map((q) => (
						<tr key={q.market}>
							<td>{q.market}</td>
							<td>{formatRs(q.reported_price)}</td>
							<td>
								{q.normal_premium_pct === null
									? "—"
									: `${q.normal_premium_pct > 0 ? "+" : ""}${q.normal_premium_pct}%`}
							</td>
							<td>{formatRs(q.realistic_price_for_you)}</td>
							<td>
								<strong>
									{formatRs(q.net_after_transport)}
								</strong>
							</td>
						</tr>
					))}
				</tbody>
			</table>
			<p className="muted small note">
				{t("nearby.note", {
					cost: t("unit.perQ", {
						value: formatRs(rec.assumptions.transport_nearby),
					}),
				})}
			</p>
		</>
	);
}
