const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const test = require('node:test');

const checker = path.resolve(__dirname, '../check-skills.cjs');
const canonicalDocs = [
  'README.md',
  'AGENTS.md',
  'CLAUDE.md',
  '.github/copilot-instructions.md',
  'doc/AI_RULES.md',
  '.github/pull_request_template.md',
];

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'skill-check-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const skills = path.join(root, '.github/skills');
  fs.mkdirSync(path.join(skills, 'example'), { recursive: true });
  fs.writeFileSync(
    path.join(skills, 'README.md'),
    '# Skills\n\n## Available skills\n\n| Skill |\n| --- |\n| [example](example/SKILL.md) |\n',
  );
  fs.writeFileSync(path.join(skills, 'shared-guidance.md'), '# Shared guidance\n');
  fs.writeFileSync(
    path.join(skills, 'example/SKILL.md'),
    '---\nname: example\ndescription: >-\n  Check a focused example.\n---\n\n' +
      '# Example\n\n[Shared](../shared-guidance.md#shared-guidance)\n',
  );
  for (const relative of canonicalDocs) {
    const file = path.join(root, relative);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, '# Canonical documentation\n');
  }
  return root;
}

function run(root) {
  return spawnSync(process.execPath, [checker, '--root', root], { encoding: 'utf8' });
}

test('accepts valid YAML metadata, index entries and local anchors', (t) => {
  const root = fixture(t);
  const result = run(root);

  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /passed/i);
});

test('rejects invalid YAML and names that differ from their directory', (t) => {
  const root = fixture(t);
  const skill = path.join(root, '.github/skills/example/SKILL.md');
  fs.writeFileSync(skill, '---\nname: wrong\ndescription: Example\n---\n');
  let result = run(root);
  assert.equal(result.status, 1, result.stdout);
  assert.match(result.stderr, /name/i);

  fs.writeFileSync(skill, '---\nname: example\nname: duplicate\ndescription: Example\n---\n');
  result = run(root);
  assert.equal(result.status, 1, result.stdout);
  assert.match(result.stderr, /front matter|yaml/i);
});

test('requires a nonempty string description and a skill file for each directory', (t) => {
  const root = fixture(t);
  const skills = path.join(root, '.github/skills');
  fs.writeFileSync(path.join(skills, 'example/SKILL.md'), '---\nname: example\ndescription: 42\n---\n');
  fs.mkdirSync(path.join(skills, 'missing'));
  const result = run(root);

  assert.equal(result.status, 1, result.stdout);
  assert.match(result.stderr, /description/i);
  assert.match(result.stderr, /missing.*SKILL\.md/i);
});

test('requires each skill exactly once in the available skills section', (t) => {
  const root = fixture(t);
  const index = path.join(root, '.github/skills/README.md');
  fs.writeFileSync(
    index,
    '# Skills\n\n## Available skills\n\n[example](example/SKILL.md)\n' +
      '[example](example/SKILL.md)\n[unknown](unknown/SKILL.md)\n',
  );
  const result = run(root);

  assert.equal(result.status, 1, result.stdout);
  assert.match(result.stderr, /exactly once/i);
  assert.match(result.stderr, /unknown|broken/i);
});

test('rejects broken local links and anchors while ignoring code examples', (t) => {
  const root = fixture(t);
  const skill = path.join(root, '.github/skills/example/SKILL.md');
  fs.appendFileSync(
    skill,
    '\n[Missing](../missing.md)\n[Missing anchor](../shared-guidance.md#absent)\n' +
      '\n```\n[Example](missing-example.md)\n```\n',
  );
  const result = run(root);

  assert.equal(result.status, 1, result.stdout);
  assert.match(result.stderr, /missing\.md/i);
  assert.match(result.stderr, /absent/i);
  assert.doesNotMatch(result.stderr, /missing-example\.md/i);
});

test('accepts links to headings containing inline code and duplicate headings', (t) => {
  const root = fixture(t);
  const skills = path.join(root, '.github/skills');
  fs.writeFileSync(
    path.join(skills, 'shared-guidance.md'),
    '# Shared guidance\n\n## `Yarn` checks\n\n## Repeated\n\n## Repeated\n',
  );
  fs.appendFileSync(
    path.join(skills, 'example/SKILL.md'),
    '\n[Code heading](../shared-guidance.md#yarn-checks)\n' +
      '[Duplicate](../shared-guidance.md#repeated-1)\n',
  );
  const result = run(root);

  assert.equal(result.status, 0, result.stderr);
});

test('rejects invalid skill names and oversized descriptions', (t) => {
  const root = fixture(t);
  const skills = path.join(root, '.github/skills');
  fs.renameSync(path.join(skills, 'example'), path.join(skills, 'bad--name'));
  fs.writeFileSync(
    path.join(skills, 'bad--name/SKILL.md'),
    `---\nname: bad--name\ndescription: ${'x'.repeat(1025)}\n---\n`,
  );
  fs.writeFileSync(path.join(skills, 'README.md'), '## Available skills\n\n[bad](bad--name/SKILL.md)\n');
  const result = run(root);

  assert.equal(result.status, 1, result.stdout);
  assert.match(result.stderr, /name must be/i);
  assert.match(result.stderr, /description/i);
});

test('requires an index and reports skills omitted from it', (t) => {
  const root = fixture(t);
  const index = path.join(root, '.github/skills/README.md');
  fs.unlinkSync(index);
  let result = run(root);
  assert.equal(result.status, 1, result.stdout);
  assert.match(result.stderr, /missing skill index/i);

  fs.writeFileSync(index, '## Available skills\n\nNo entries.\n');
  result = run(root);
  assert.equal(result.status, 1, result.stdout);
  assert.match(result.stderr, /example must be listed exactly once \(found 0\)/i);
});

test('rejects links that escape the repository, including symlinks', (t) => {
  const root = fixture(t);
  const skills = path.join(root, '.github/skills');
  fs.symlinkSync(__filename, path.join(skills, 'external.txt'));
  fs.appendFileSync(
    path.join(skills, 'example/SKILL.md'),
    '\n[Outside](../../../../outside.md)\n[Symlink](../external.txt)\n',
  );
  const result = run(root);

  assert.equal(result.status, 1, result.stdout);
  assert.match(result.stderr, /link escapes repository: \.\.\/\.\.\/\.\.\/\.\.\/outside\.md/i);
  assert.match(result.stderr, /link escapes repository: \.\.\/external\.txt/i);
});

test('requires every canonical AI documentation file', (t) => {
  const root = fixture(t);
  for (const relative of canonicalDocs) {
    const file = path.join(root, relative);
    fs.unlinkSync(file);
    const result = run(root);

    assert.equal(result.status, 1, `${relative}: ${result.stdout}`);
    assert.ok(result.stderr.includes(`${relative}: missing canonical AI documentation file`), result.stderr);
    fs.writeFileSync(file, '# Canonical documentation\n');
  }
});

test('checks links and anchors outside skills without requiring Git tracking', (t) => {
  const root = fixture(t);
  for (const relative of ['AGENTS.md', 'doc/new.md', '.github/agents/example.agent.md']) {
    const file = path.join(root, relative);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(
      file,
      '# Documentation\n\n[Missing](/missing.md)\n[Anchor](/README.md#absent)\n' +
        '\n```\n[Example](missing-example.md)\n```\n',
    );
    const result = run(root);

    assert.equal(result.status, 1, `${relative}: ${result.stdout}`);
    assert.ok(result.stderr.includes(`${relative}: broken local link: /missing.md`), result.stderr);
    assert.ok(result.stderr.includes(`${relative}: missing anchor in link: /README.md#absent`), result.stderr);
    assert.doesNotMatch(result.stderr, /missing-example\.md/);
    fs.writeFileSync(file, '# Documentation\n');
  }
});

test('accepts directory links and root-relative links without checking external URLs', (t) => {
  const root = fixture(t);
  fs.appendFileSync(
    path.join(root, '.github/skills/example/SKILL.md'),
    '\n[Directory](../../../doc/)\n[Root](/README.md#canonical-documentation)\n',
  );
  fs.writeFileSync(
    path.join(root, 'doc/guide.MD'),
    '# Guide\n\n[Root](/README.md#canonical-documentation)\n' +
      '[External](https://example.invalid/missing)\n' +
      '[Protocol relative](//example.invalid/missing)\n',
  );
  const result = run(root);

  assert.equal(result.status, 0, result.stderr);
});

test('rejects broken links in uppercase Markdown files', (t) => {
  const root = fixture(t);
  fs.writeFileSync(path.join(root, 'GUIDE.MD'), '# Guide\n\n[Missing](missing.md)\n');
  const result = run(root);

  assert.equal(result.status, 1, result.stdout);
  assert.match(result.stderr, /GUIDE\.MD: broken local link: missing\.md/);
});

test('ignores generated directories and does not follow Markdown or directory symlinks', (t) => {
  const root = fixture(t);
  for (const directory of ['.git', '.idea', '.yarn', '.angular', '.cache', 'node_modules', 'dist', 'coverage', 'build']) {
    fs.mkdirSync(path.join(root, directory), { recursive: true });
    fs.writeFileSync(path.join(root, directory, 'ignored.md'), '[Broken](missing.md)\n');
  }
  const outside = fixture(t);
  fs.writeFileSync(path.join(outside, 'external.md'), '[Broken](missing-external.md)\n');
  fs.symlinkSync(outside, path.join(root, 'linked-directory'));
  fs.symlinkSync(path.join(outside, 'external.md'), path.join(root, 'linked.md'));
  const result = run(root);

  assert.equal(result.status, 0, result.stderr);
});

test('requires canonical documents to be regular files, not directories or symlinks', (t) => {
  const root = fixture(t);
  const file = path.join(root, 'AGENTS.md');
  fs.unlinkSync(file);
  fs.mkdirSync(file);
  let result = run(root);

  assert.equal(result.status, 1, result.stdout);
  assert.match(result.stderr, /AGENTS\.md: missing canonical AI documentation file/);
  fs.rmdirSync(file);
  fs.symlinkSync(__filename, file);
  result = run(root);
  assert.equal(result.status, 1, result.stdout);
  assert.match(result.stderr, /AGENTS\.md: missing canonical AI documentation file/);
});

test('rejects invalid command-line arguments', () => {
  const result = spawnSync(process.execPath, [checker, '--root'], { encoding: 'utf8' });

  assert.equal(result.status, 2, result.stdout);
  assert.match(result.stderr, /usage/i);
});
