// Location helpers. The farmer's position is only used here, in the browser; it is never sent
// to any server (district centres come with /districts).

const LOC_KEY = "lastLocation";
const FAR_KM = 150; // beyond this, "nearest" is a different region: say so

export function distanceKm(a, b) {
	const rad = (d) => (d * Math.PI) / 180;
	const dLat = rad(b.lat - a.lat);
	const dLon = rad(b.lon - a.lon);
	const h =
		Math.sin(dLat / 2) ** 2 +
		Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLon / 2) ** 2;
	return 6371 * 2 * Math.asin(Math.sqrt(h));
}

// Nearest district (with a known centre) to a position: { district, km, far } or null.
export function nearestDistrict(districts, pos) {
	let best = null;
	for (const d of districts) {
		if (d.lat === null || d.lon === null) continue;
		const km = distanceKm(pos, d);
		if (!best || km < best.km) best = { district: d, km };
	}
	return best && { ...best, km: Math.round(best.km), far: best.km > FAR_KM };
}

export const savedLocation = () => {
	try {
		return JSON.parse(localStorage.getItem(LOC_KEY));
	} catch {
		return null;
	}
};

// Resolves to { lat, lon } or rejects with "denied" | "unavailable".
export function getLocation() {
	return new Promise((resolve, reject) => {
		if (!navigator.geolocation) return reject("unavailable");
		navigator.geolocation.getCurrentPosition(
			(p) => {
				const pos = {
					lat: Number(p.coords.latitude.toFixed(3)),
					lon: Number(p.coords.longitude.toFixed(3)),
				};
				resolve(pos);
			},
			(err) => reject(err.code === 1 ? "denied" : "unavailable"),
			{ enableHighAccuracy: false, timeout: 15000, maximumAge: 3600000 }
		);
	});
}

// True if the browser will give the location without asking again.
export async function locationAlreadyAllowed() {
	try {
		const p = await navigator.permissions?.query({ name: "geolocation" });
		return p?.state === "granted";
	} catch {
		return false;
	}
}

// ---------------- district from GPS via OpenStreetMap ----------------
// Sends the position rounded to ~1 km to OpenStreetMap Nominatim (public, no key; results
// (c) OpenStreetMap contributors). Only called when the farmer asks for their location.
const REVERSE_URL = "https://nominatim.openstreetmap.org/reverse";

export async function reverseDistrict(pos) {
	const params = new URLSearchParams({
		lat: pos.lat.toFixed(2),
		lon: pos.lon.toFixed(2),
		format: "json",
		zoom: "8",
		"accept-language": "en",
	});
	const ctrl = new AbortController();
	const timer = setTimeout(() => ctrl.abort(), 8000);
	try {
		const res = await fetch(`${REVERSE_URL}?${params}`, {
			signal: ctrl.signal,
		});
		if (!res.ok) return null;
		const a = (await res.json()).address || {};
		const district = a.state_district || a.county || a.city_district;
		return district ? { district, state: a.state || null } : null;
	} catch {
		return null;
	} finally {
		clearTimeout(timer);
	}
}

// OpenStreetMap (current official) names -> spellings used in the Agmarknet price data.
const ALIASES = {
	bengaluruurban: ["bangalore"],
	bengalururural: ["bangalore"],
	belagavi: ["belgaum"],
	ballari: ["bellary"],
	vijayapura: ["bijapur"],
	kalaburagi: ["gulbarga"],
	mysuru: ["mysore"],
	shivamogga: ["shimoga"],
	tumakuru: ["tumkur"],
	chikkamagaluru: ["chikmagalur"],
	chamarajanagar: ["chamrajnagar"],
	ahilyanagar: ["ahmednagar"],
	chhatrapatisambhajinagar: ["aurangabad", "chattrapatisambhajinagar"],
	dharashiv: ["osmanabad", "usmanabad"],
	prayagraj: ["allahabad"],
	ayodhya: ["faizabad"],
	uttarakannada: ["karwar", "uttarkannad"],
	dakshinakannada: ["mangalore", "dakshinkannad"],
	amravati: ["amarawati"],
	jhunjhunu: ["jhunjunu"],
	rajsamand: ["rajasamand"],
	sawaimadhopur: ["swaimadhopur"],
	santravidasnagar: ["bhadohi"],
	farrukhabad: ["farukhabad"],
	kannauj: ["kannuj"],
	lakhimpurkheri: ["khiri", "lakhimpur"],
	kheri: ["khiri", "lakhimpur"],
	pilibhit: ["pillibhit"],
};

const norm = (s) =>
	String(s)
		.toLowerCase()
		.replace(/\bdistrict\b/g, "")
		.replace(/[^a-z]/g, "");

// All keys a price-data district name can be matched by: "Madikeri(Kodagu)" -> madikerikodagu,
// madikeri, kodagu.
const keysOf = (name) => {
	const inner = (String(name).match(/\(([^)]*)\)/) || [])[1];
	return [
		norm(name),
		norm(String(name).replace(/\(.*?\)/g, "")),
		inner && norm(inner),
	].filter(Boolean);
};

// The district in `districts` that is the farmer's own district, or null.
export function matchDistrict(districts, found) {
	if (!found) return null;
	const k = norm(found.district);
	const wanted = new Set([k, ...(ALIASES[k] || [])]);
	const sameState = (d) =>
		!found.state || norm(d.state) === norm(found.state);
	return (
		districts.find(
			(d) => sameState(d) && keysOf(d.district).some((x) => wanted.has(x))
		) || null
	);
}

// Where the farmer is, for this crop's district list:
//   { district, km, own: true }                   their own district has data
//   { district, km, own: false, yours, far }      nearest district with data (by centre)
//   { own: false, yours }                         no data near and no centres known
export function placeFor(districts, loc) {
	const own = matchDistrict(districts, loc.found);
	if (own) return { district: own, km: 0, own: true };
	const near = nearestDistrict(districts, loc);
	return near
		? { ...near, own: false, yours: loc.found?.district }
		: loc.found
			? { own: false, yours: loc.found.district }
			: null;
}

export const saveLocation = (loc) =>
	localStorage.setItem(LOC_KEY, JSON.stringify(loc));

// Position + its district (looked up again only if the farmer moved more than ~2 km), saved on
// this device for the next visit.
export async function resolveLocation(pos) {
	const prev = savedLocation();
	const found =
		prev?.found && distanceKm(prev, pos) < 2
			? prev.found
			: await reverseDistrict(pos);
	const loc = { ...pos, found };
	saveLocation(loc);
	return loc;
}
