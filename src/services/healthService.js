import apiClient from "@/services/apiClient";

export const getHealth = async () => {
	const { data } = await apiClient.get("/health");
	return data;
};

export const getDbHealth = async () => {
	const { data } = await apiClient.get("/health/db");
	return data;
};
