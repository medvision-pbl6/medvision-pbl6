import js from '@eslint/js'
import babelParser from '@babel/eslint-parser'
import globals from 'globals'

const sharedGlobals = {
  ...globals.browser,
  ...globals.es2022,
}

const sharedRules = {
  // TypeScript 7 (`tsc --noEmit` with `noUnusedLocals` & `noUnusedParameters`) enforces symbol & JSX/type usage;
  // ESLint `js.configs.recommended` enforces runtime JS/AST quality rules across all TS/TSX modules.
  'no-undef': 'off',
  'no-unused-vars': 'off',
}

export default [
  { ignores: ['dist/**', 'node_modules/**', 'coverage/**'] },
  js.configs.recommended,
  {
    files: ['**/*.ts'],
    languageOptions: {
      parser: babelParser,
      parserOptions: {
        requireConfigFile: false,
        ecmaVersion: 'latest',
        sourceType: 'module',
        babelOptions: {
          presets: ['@babel/preset-typescript'],
        },
      },
      globals: sharedGlobals,
    },
    rules: sharedRules,
  },
  {
    files: ['**/*.tsx'],
    languageOptions: {
      parser: babelParser,
      parserOptions: {
        requireConfigFile: false,
        ecmaVersion: 'latest',
        sourceType: 'module',
        ecmaFeatures: { jsx: true },
        babelOptions: {
          presets: ['@babel/preset-typescript'],
          plugins: ['@babel/plugin-syntax-jsx'],
        },
      },
      globals: sharedGlobals,
    },
    rules: sharedRules,
  },
]
