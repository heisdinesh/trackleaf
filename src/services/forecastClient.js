// @/services/forecastClient.js - talks to the FastAPI forecast service (dev/forecast)
import axios from "axios";
import envConfig from "@/config/envConfig";

const forecastClient = axios.create({
	baseURL: envConfig.NEXT_PUBLIC_FORECAST_API,
	// The first request for a crop/state trains its models, which can take ~20 s.
	timeout: 90000,
});

export default forecastClient;
