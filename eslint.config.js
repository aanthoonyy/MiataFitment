import globals from "globals";
import js from "@eslint/js";
import tseslint from "typescript-eslint";
import react from "eslint-plugin-react";
import reactRecommended from "eslint-plugin-react/configs/recommended.js";
import reactJsxRuntime from "eslint-plugin-react/configs/jsx-runtime.js";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";
import jsxA11y from "eslint-plugin-jsx-a11y";

// CONVENTIONS.md says why; this file is the part a tool can check.

const TYPES_LIVE_IN_TYPES = {
  selector: ":matches(TSInterfaceDeclaration, TSTypeAliasDeclaration)",
  message: "§20: types and interfaces live in src/types, by topic; component props in src/types/props.",
};

const ONLY_TYPES = {
  selector:
    ":matches(Program > :not(ImportDeclaration, ExportNamedDeclaration, TSInterfaceDeclaration, TSTypeAliasDeclaration), ExportNamedDeclaration > :matches(VariableDeclaration, FunctionDeclaration, ClassDeclaration, TSEnumDeclaration))",
  message: "§20: files in src/types hold types and interfaces only.",
};

// CONVENTIONS.md rules that no off-the-shelf rule covers. The numbers are its sections.
export const HOUSE_RULES = [
  TYPES_LIVE_IN_TYPES,
  {
    selector: "Literal[raw=/^25[.]4$/]",
    message: "§5: conversions live in utils/unitConversions.",
  },
  {
    selector: "MemberExpression[property.name=/^(degToRad|radToDeg)$/]",
    message: "§5: use degreesToRadians / radiansToDegrees from utils/unitConversions.",
  },
  {
    selector: "BinaryExpression:matches([operator='*'], [operator='/']):matches([left.value=180], [right.value=180])",
    message: "§5: use degreesToRadians / radiansToDegrees from utils/unitConversions.",
  },
  {
    selector: "ArrayExpression:has(Literal[value='FL']):has(Literal[value='BR'])",
    message: "§7: iterate CORNERS instead of retyping it.",
  },
  {
    selector:
      "ConditionalExpression[consequent.property.name=/^(front|rideHeightFront)/][alternate.property.name=/^(rear|rideHeightRear)/]",
    message: "§10: take the slice from axleSettings.",
  },
  {
    selector: "CallExpression[callee.name=/^use[A-Z].*Store$/][arguments.length=0]",
    message: "§11: a store hook without a selector re-renders on every change.",
  },
  {
    selector:
      "CallExpression:matches([callee.name='useEffect'], [callee.property.name='useEffect']) > ArrowFunctionExpression > BlockStatement[body.length=1] > ExpressionStatement > CallExpression[callee.name=/^set[A-Z]/]",
    message: "§12: this effect only copies state. Derive it, or set it where the change happens.",
  },
  {
    selector:
      "JSXAttribute[name.name=/^(alt|title|label|placeholder|aria-label|aria-description)$/] > Literal[value=/[A-Za-z]/]",
    message: "§6: text people read comes from STRINGS.",
  },
  {
    selector: ":matches(JSXElement, JSXFragment) > JSXExpressionContainer > LogicalExpression[operator='&&']",
    message: "§19: use `condition ? <Thing /> : null`. A falsy 0 on the left of && is drawn on the page.",
  },
  {
    selector: "ExportDefaultDeclaration",
    message: "§19: export by name, so a component is called the same thing everywhere.",
  },
];

// Only for components: useThreeScene really does need every setting.
const COMPONENT_RULES = [
  {
    selector:
      "FunctionDeclaration[id.name=/^[A-Z]/] > ObjectPattern > TSTypeAnnotation > TSTypeLiteral[members.length>=2]",
    message: "§20: name these props and put them in src/types/props.",
  },
  {
    selector:
      "CallExpression[callee.name='useFitmentStore'] > ArrowFunctionExpression > MemberExpression[object.type='Identifier'][property.name='settings']",
    message: "§11: subscribe to one setting, or read getState() inside the handler.",
  },
  {
    selector:
      "JSXOpeningElement[name.name=/^(Checkbox|Slider)$/]:not(:has(JSXAttribute[name.name=/^(id|aria-label|aria-labelledby)$/]))",
    message: "Accessibility: give this control an id with a matching Label, or an aria-label.",
  },
];

const layer = (files, forbidden, why) => ({
  files,
  rules: {
    "@typescript-eslint/no-restricted-imports": [
      "error",
      { patterns: [{ group: forbidden.flatMap((name) => [`@/${name}`, `@/${name}/**`]), message: `§18: ${why}` }] },
    ],
  },
});

export default [
  { ignores: ["dist/**", "node_modules/**", "models/**", "public/**"] },
  { linterOptions: { reportUnusedDisableDirectives: "error" } },

  js.configs.recommended,

  ...[...tseslint.configs.strictTypeChecked, ...tseslint.configs.stylisticTypeChecked].map((config) => ({
    ...config,
    files: ["src/**/*.{ts,tsx}"],
  })),

  {
    files: ["src/**/*.{ts,tsx}"],
    languageOptions: {
      globals: globals.browser,
      parserOptions: { project: "./tsconfig.json", ecmaFeatures: { jsx: true } },
    },
    settings: {
      react: { version: "detect" },
      "jsx-a11y": { components: { Button: "button", Input: "input", Label: "label" } },
    },
    plugins: { react, "react-hooks": reactHooks, "react-refresh": reactRefresh, "jsx-a11y": jsxA11y },
    rules: {
      ...reactRecommended.rules,
      ...reactJsxRuntime.rules,
      ...reactHooks.configs["recommended-latest"].rules,
      ...jsxA11y.flatConfigs.recommended.rules,

      // Real bugs
      "@typescript-eslint/no-floating-promises": "error",
      "@typescript-eslint/no-misused-promises": "error",
      "@typescript-eslint/switch-exhaustiveness-check": ["error", { considerDefaultExhaustiveForUnions: false }],
      eqeqeq: ["error", "always"],
      "no-nested-ternary": "error",
      "react/function-component-definition": ["error", { namedComponents: "function-declaration" }],
      "react/no-unstable-nested-components": ["error", { allowAsProps: true }],

      // House style
      "@typescript-eslint/consistent-type-imports": "error",
      "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
      "@typescript-eslint/max-params": ["error", { max: 4 }],
      "react/jsx-no-literals": ["error", { allowedStrings: ["→", "›", "±"] }],
      "no-restricted-syntax": ["error", ...HOUSE_RULES],

      // Presets tuned for this repo
      "@typescript-eslint/no-confusing-void-expression": ["error", { ignoreArrowShorthand: true }],
      "@typescript-eslint/restrict-template-expressions": ["error", { allowNumber: true }],
      // `disabled || value <= min` must stay `||`: with `??`, disabled={false} would win.
      "@typescript-eslint/prefer-nullish-coalescing": ["error", { ignorePrimitives: { boolean: true, string: true } }],
      // The local garage is async on purpose, to match the network one.
      "@typescript-eslint/require-await": "off",
      // type or interface is not worth a rule; Settings must stay a type (see its comment).
      "@typescript-eslint/consistent-type-definitions": "off",
      // Cleaner as `isMesh` than as a class instance check; three's own docs do this.
      "@typescript-eslint/no-unsafe-class-instance-assignment": "off",
      "@typescript-eslint/non-nullable-type-assertion-style": "off",
      // Feature flags such as STICKERS_AVAILABLE are constant on purpose.
      "@typescript-eslint/no-unnecessary-condition": "off",
      "@typescript-eslint/prefer-optional-chain": "off",
      "jsx-a11y/no-autofocus": "off",
      "jsx-a11y/label-has-associated-control": ["error", { labelComponents: ["Label"], assert: "htmlFor" }],
      "react/prop-types": "off",
      "react-refresh/only-export-components": ["error", { allowConstantExport: true }],
    },
  },

  layer(
    ["src/{utils,constants,types,lib,i18n}/**"],
    ["components", "pages", "hooks", "stores", "services", "provider", "assets"],
    "pure code imports no other layer.",
  ),
  layer(
    ["src/services/**"],
    ["components", "pages", "hooks", "stores", "provider", "assets"],
    "services only talk to the network.",
  ),
  layer(
    ["src/assets/**"],
    ["components", "pages", "hooks", "stores", "services", "provider"],
    "assets build Three.js objects from arguments.",
  ),
  layer(["src/stores/**"], ["components", "pages", "hooks", "provider", "assets"], "stores hold state."),
  layer(
    ["src/{components,pages}/**"],
    ["assets", "lib/supabase"],
    "components render; go through a hook, store or service.",
  ),

  {
    files: ["src/{components,pages}/**"],
    ignores: ["src/components/ui/**"],
    rules: { "no-restricted-syntax": ["error", ...HOUSE_RULES, ...COMPONENT_RULES] },
  },

  // The one place conversions are written out, and the one place front/rear is split.
  {
    files: ["src/utils/unitConversions.ts", "src/utils/axleSettings.ts"],
    rules: { "no-restricted-syntax": ["error", TYPES_LIVE_IN_TYPES] },
  },
  { files: ["src/types/**"], rules: { "no-restricted-syntax": ["error", ONLY_TYPES] } },
  // Vite reads its environment types from this file.
  { files: ["src/vite-env.d.ts"], rules: { "no-restricted-syntax": "off" } },
  // shadcn files are vendored: keep the bug rules, drop the style ones.
  {
    files: ["src/components/ui/**"],
    rules: {
      "react-refresh/only-export-components": "off",
      "jsx-a11y/heading-has-content": "off",
      "jsx-a11y/label-has-associated-control": "off",
    },
  },

  { files: ["*.config.{js,ts}"], languageOptions: { globals: globals.node } },
  { files: ["*.config.ts"], languageOptions: { parser: tseslint.parser } },
];
