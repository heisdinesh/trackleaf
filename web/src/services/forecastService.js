import forecastClient from "@/services/forecastClient";

const get = async (path, params) => {
	const { data } = await forecastClient.get(path, { params });
	return data;
};

export const getMeta = () => get("/meta");

export const getMarkets = (commodity) =>
	get("/markets", { commodity, limit: 500 });

export const getRecommendation = ({
	commodity,
	market,
	state,
	asOf,
	quantity,
}) =>
	get("/recommend", {
		commodity,
		market,
		state,
		as_of: asOf,
		quantity_quintals: quantity,
	});

export const getForecast = ({ commodity, market, state, asOf, horizon }) =>
	get("/forecast", { commodity, market, state, as_of: asOf, horizon });

export const getHistory = ({ commodity, market, state, start, end }) =>
	get("/history", { commodity, market, state, start, end });

export const getExplanation = ({
	commodity,
	market,
	state,
	asOf,
	quantity,
	language,
}) =>
	get("/explain", {
		commodity,
		market,
		state,
		as_of: asOf,
		quantity_quintals: quantity,
		language,
	});

export const getEvaluation = ({ commodity, market, state }) =>
	get("/evaluation", { commodity, market, state });

export const getBacktest = ({ commodity, market, state }) =>
	get("/backtest", { commodity, market, state });

// `t` is the i18n translate function; server-provided `detail` text is shown as-is.
export const errorMessage = (err, t) =>
	err?.response?.data?.detail ||
	(err?.code === "ERR_NETWORK" ? t("error.network") : err?.message) ||
	t("error.generic");

export const getDistricts = (commodity) => get("/districts", { commodity });

export const getDistrictPlan = ({
	commodity,
	state,
	district,
	asOf,
	quantity,
	harvested,
	shelfLife,
	storage,
}) =>
	get("/district_plan", {
		commodity,
		state,
		district,
		as_of: asOf,
		quantity_quintals: quantity,
		harvested,
		...(shelfLife ? { shelf_life: true, storage } : {}),
	});
