"use client";

import {
	Fragment,
	createContext,
	useCallback,
	useContext,
	useEffect,
	useMemo,
	useState,
} from "react";
import { formatDate } from "@/components/forecast/format";
import { DEFAULT_LANG, LANGUAGES, MESSAGES } from "./languages";

const STORAGE_KEY = "lang";

// Fills `{name}` placeholders. If any value is a React element, returns an array of nodes
// so callers can embed <strong> etc. inside translated sentences.
function interpolate(template, vars) {
	if (!vars) return template;
	const parts = template.split(/\{(\w+)\}/);
	const rich = parts.some(
		(p, i) => i % 2 === 1 && vars[p] !== null && typeof vars[p] === "object"
	);
	const nodes = parts.map((p, i) =>
		i % 2 === 0 ? p : p in vars ? vars[p] : `{${p}}`
	);
	if (!rich) return nodes.join("");
	return nodes.map((n, i) => <Fragment key={i}>{n}</Fragment>);
}

function translate(lang, key, vars) {
	const template = MESSAGES[lang]?.[key] ?? MESSAGES[DEFAULT_LANG][key];
	if (template === undefined) {
		if (process.env.NODE_ENV !== "production")
			console.warn(`Missing translation key: ${key}`);
		return key;
	}
	return interpolate(template, vars);
}

const I18nContext = createContext(null);

export function I18nProvider({ children }) {
	const [lang, setLangState] = useState(DEFAULT_LANG);

	// URL (?lang=kn) wins over the saved choice, so shared links open in the sender's language.
	useEffect(() => {
		const fromUrl = new URLSearchParams(window.location.search).get("lang");
		const saved = localStorage.getItem(STORAGE_KEY);
		const initial = [fromUrl, saved].find((l) => l && MESSAGES[l]);
		if (initial) setLangState(initial);
	}, []);

	useEffect(() => {
		document.documentElement.lang = lang;
	}, [lang]);

	const setLang = useCallback((next) => {
		if (!MESSAGES[next]) return;
		setLangState(next);
		localStorage.setItem(STORAGE_KEY, next);
		const url = new URL(window.location.href);
		if (url.searchParams.has("lang")) {
			url.searchParams.set("lang", next);
			window.history.replaceState(null, "", url);
		}
	}, []);

	const value = useMemo(() => {
		const info = LANGUAGES.find((l) => l.code === lang);
		return {
			lang,
			setLang,
			locale: info.locale,
			// Language name sent to the Gemini explainer.
			aiLanguage: info.aiLanguage,
			t: (key, vars) => translate(lang, key, vars),
			date: (iso, opts) =>
				formatDate(iso, { ...opts, locale: info.locale }),
		};
	}, [lang, setLang]);

	return (
		<I18nContext.Provider value={value}>{children}</I18nContext.Provider>
	);
}

export function useI18n() {
	const ctx = useContext(I18nContext);
	if (!ctx) throw new Error("useI18n must be used inside <I18nProvider>");
	return ctx;
}

export function LanguageSelect() {
	const { lang, setLang, t } = useI18n();
	return (
		<label className="lang-select">
			<span className="visually-hidden">{t("lang.label")}</span>
			<span aria-hidden="true">🌐</span>
			<select value={lang} onChange={(e) => setLang(e.target.value)}>
				{LANGUAGES.map((l) => (
					<option key={l.code} value={l.code} lang={l.code}>
						{l.name}
					</option>
				))}
			</select>
		</label>
	);
}
