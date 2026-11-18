import { useI18n } from "@/i18n/I18nProvider";
import { formatRs } from "./format";

export default function ForecastTable({ forecasts }) {
	const { t, date: formatDate } = useI18n();
	return (
		<table className="data-table">
			<thead>
				<tr>
					<th>{t("table.horizon")}</th>
					<th>{t("table.ourForecast")}</th>
					<th>{t("table.naive")}</th>
					<th>{t("table.lastYear")}</th>
					<th>{t("table.actual")}</th>
				</tr>
			</thead>
			<tbody>
				{forecasts.map((f) => (
					<tr key={f.horizon_days}>
						<td>
							{t("table.days", { n: f.horizon_days })}
							<span className="cell-sub">
								{formatDate(f.target_date)}
							</span>
						</td>
						<td>
							<strong>{formatRs(f.forecast)}</strong>
							<span className="cell-sub">
								{formatRs(f.range_p10_p90[0])}–
								{formatRs(f.range_p10_p90[1])}
							</span>
						</td>
						<td>{formatRs(f.baseline_naive)}</td>
						<td>{formatRs(f.baseline_same_week_last_year)}</td>
						<td>
							{f.actual === null ? (
								<span className="muted">
									{t("table.notKnown")}
								</span>
							) : (
								formatRs(f.actual)
							)}
						</td>
					</tr>
				))}
			</tbody>
		</table>
	);
}
