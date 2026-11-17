import en from "./messages/en";
import hi from "./messages/hi";
import kn from "./messages/kn";
import mr from "./messages/mr";
import ta from "./messages/ta";
import te from "./messages/te";

export const DEFAULT_LANG = "en";

// `name` is shown in the picker in its own script. `aiLanguage` goes to /explain so the
// Gemini advice comes back in the same language as the UI.
export const LANGUAGES = [
	{
		code: "en",
		name: "English",
		locale: "en-IN",
		aiLanguage: "simple English",
	},
	{
		code: "hi",
		name: "हिन्दी",
		locale: "hi-IN",
		aiLanguage: "simple Hindi (Devanagari script)",
	},
	{
		code: "kn",
		name: "ಕನ್ನಡ",
		locale: "kn-IN",
		aiLanguage: "simple Kannada (Kannada script)",
	},
	{
		code: "te",
		name: "తెలుగు",
		locale: "te-IN",
		aiLanguage: "simple Telugu (Telugu script)",
	},
	{
		code: "ta",
		name: "தமிழ்",
		locale: "ta-IN",
		aiLanguage: "simple Tamil (Tamil script)",
	},
	{
		code: "mr",
		name: "मराठी",
		locale: "mr-IN",
		aiLanguage: "simple Marathi (Devanagari script)",
	},
];

export const MESSAGES = { en, hi, kn, te, ta, mr };
