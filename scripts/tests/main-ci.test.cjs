const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const yaml = require('js-yaml');

const workflow = yaml.load(fs.readFileSync(
  path.resolve(__dirname, '../../.github/workflows/main.yml'),
  'utf8',
));

test('merge groups run the existing build gates', () => {
  assert.deepEqual(workflow.on.merge_group, { types: ['checks_requested'] });
  const gates = [
    'lint-typescript',
    'lint-scss',
    'lint-documentation',
    'lint-workflows',
    'test-unit',
    'check-translations',
    'check-untranslated-text-tags',
    'check-docker-base-image-updates',
  ];
  assert.deepEqual(workflow.jobs.build.needs, gates);
  for (const id of [...gates, 'build']) {
    assert.ok(workflow.jobs[id], `Missing CI job: ${id}`);
    assert.equal(workflow.jobs[id].if, undefined, `${id} must not filter merge groups`);
    assert.notEqual(workflow.jobs[id]['continue-on-error'], true);
  }
});

test('headers of the built production image are checked', () => {
  const { steps } = workflow.jobs.build;
  const build = steps.findIndex(({ run }) => run?.startsWith('docker build '));
  const check = steps.findIndex(({ run }) => run === 'make EXECUTION_ENV=ci check-production-image');

  assert.ok(build !== -1 && check > build);
  assert.ok(steps[build].run.endsWith(`--tag ${steps[check].env.IMAGE}`));
  assert.equal(steps[check].if, undefined);
  assert.notEqual(steps[check]['continue-on-error'], true);
});
