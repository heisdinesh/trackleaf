// @/services/apiClient.js
import axios from "axios";
import envConfig from "@/config/envConfig";

const apiClient = axios.create({
	baseURL: envConfig.NEXT_PUBLIC_SERVER,
	withCredentials: true,
	timeout: 10000,
});

export default apiClient;
