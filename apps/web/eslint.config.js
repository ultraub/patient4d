import js from '@eslint/js';
import reactHooks from 'eslint-plugin-react-hooks';
import tseslint from 'typescript-eslint';

// Module boundaries: a workstream directory may import the shared contracts,
// the shared state, the data layer and the shared look (src/ui), but never another workstream's directory.
const WORKSTREAM_DIRS = ['avatar', 'clinical', 'copilot', 'imaging', 'timeline'];
const boundary = (dir) => ({
  files: [`src/${dir}/**/*.{ts,tsx}`],
  rules: {
    'no-restricted-imports': [
      'error',
      {
        patterns: [
          {
            group: WORKSTREAM_DIRS.filter((d) => d !== dir).map((d) => `**/${d}/**`),
            message: 'Workstream modules must not import each other. Share through @patient4d/contracts or src/state.',
          },
          { group: ['**/workspace/**', '**/harness/**'], message: 'Modules must not import the shell or the harnesses.' },
        ],
      },
    ],
  },
});

export default tseslint.config(
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    plugins: { 'react-hooks': reactHooks },
    rules: { ...reactHooks.configs.recommended.rules },
  },
  ...WORKSTREAM_DIRS.map(boundary),
  {
    // The avatar renders state it is given. It must not fetch data or call the agent.
    files: ['src/avatar/**/*.{ts,tsx}'],
    rules: {
      'no-restricted-imports': [
        'error',
        {
          patterns: [
            { group: ['**/data/**', '**/state/**'], message: 'The avatar is a pure component: props in, callbacks out.' },
            { group: ['**/clinical/**', '**/copilot/**', '**/imaging/**', '**/timeline/**', '**/workspace/**', '**/harness/**'], message: 'The avatar must not import other modules.' },
          ],
        },
      ],
    },
  },
);
