import { useI18n } from "@/i18n/I18nProvider";
import { formatRs } from "./format";

// What the farmer loses if the advice turns out wrong (computed by the API).
export default function RiskNote({ risk, market }) {
	const { t } = useI18n();
	if (!risk || !(risk.loss_total > 0)) return null;
	const n = risk.chance === null ? null : Math.round(risk.chance * 10);
	return (
		<div className="simple-risk">
			<strong>{t("risk.title")}</strong>
			<p>
				{t(`risk.${risk.scenario}`, {
					price: formatRs(risk.bad_case_price),
					loss: formatRs(risk.loss_total),
					nearby: market || "",
				})}
				{n !== null && (
					<>
						{" "}
						{n < 1 ? t("risk.chanceLow") : t("risk.chance", { n })}
					</>
				)}
			</p>
		</div>
	);
}
