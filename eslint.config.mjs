import js from "@eslint/js";
import eslintConfigPrettier from "eslint-config-prettier";
import globals from "globals";
import reactPlugin from "eslint-plugin-react";

const eslintConfig = [
	js.configs.recommended,
	eslintConfigPrettier,
	{
		files: ["**/*.{js,jsx,mjs}"],
		plugins: { react: reactPlugin },
		languageOptions: {
			parserOptions: { ecmaFeatures: { jsx: true } },
			globals: { ...globals.browser, ...globals.node },
		},
		rules: {
			"react/jsx-uses-vars": "error",
			"react/jsx-uses-react": "error",
		},
	},
	{ ignores: ["node_modules/**", ".next/**", "out/**"] },
];

export default eslintConfig;
