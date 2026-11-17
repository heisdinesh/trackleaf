const rs = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });

export const formatRs = (v) =>
	v === null || v === undefined || Number.isNaN(v) ? "—" : `₹${rs.format(v)}`;

export const formatPct = (v, digits = 1) =>
	v === null || v === undefined ? "—" : `${(v * 100).toFixed(digits)}%`;

// `locale` translates month names; digits stay Latin so prices and dates read the same in every language.
export function formatDate(iso, { short = false, locale = "en-IN" } = {}) {
	if (!iso) return "—";
	const d = new Date(`${iso}T00:00:00Z`);
	return d.toLocaleDateString(locale, {
		numberingSystem: "latn",
		day: "numeric",
		month: "short",
		...(short ? {} : { year: "numeric" }),
		timeZone: "UTC",
	});
}

export const addDays = (iso, n) => {
	const d = new Date(`${iso}T00:00:00Z`);
	d.setUTCDate(d.getUTCDate() + n);
	return d.toISOString().slice(0, 10);
};

export const titleCase = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);

// Labels live in the i18n messages under `action.<KEY>`.
export const ACTION_TONES = {
	HOLD: "hold",
	SELL_NOW: "sell",
	SELL_NEARBY: "nearby",
};

// Crop names come from /meta in lowercase English; translate known ones, else title-case.
export const cropName = (t, c) => {
	const name = t(`crop.${c}`);
	return name === `crop.${c}` ? titleCase(c) : name;
};
