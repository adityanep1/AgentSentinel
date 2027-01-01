import js from "@eslint/js";
export default [
  {
    files: ["**/*.{js,jsx}"],
    languageOptions: {
      parserOptions: { ecmaFeatures: { jsx: true } },
      globals: Object.fromEntries(
        [
          "process",
          "document",
          "window",
          "FormData",
          "Response",
          "URL",
          "AbortController",
          "TextDecoder",
          "fetch",
          "setTimeout",
          "clearTimeout",
        ].map((k) => [k, "readonly"]),
      ),
    },
    rules: { ...js.configs.recommended.rules, "no-unused-vars": "off" },
  },
];
