#!/usr/bin/env node

const fs = require('node:fs');
const path = require('node:path');
const yaml = require('js-yaml');

const rootArgument = process.argv.slice(2);
if (rootArgument.length !== 0 && (rootArgument.length !== 2 || rootArgument[0] !== '--root')) {
  console.error('Usage: node scripts/check-skills.cjs [--root DIRECTORY]');
  process.exit(2);
}

const root = path.resolve(rootArgument[1] || path.join(__dirname, '..'));
const skillsDirectory = path.join(root, '.github/skills');
const indexFile = path.join(skillsDirectory, 'README.md');
const sharedFile = path.join(skillsDirectory, 'shared-guidance.md');
const canonicalDocs = [
  'README.md',
  'AGENTS.md',
  'CLAUDE.md',
  '.github/copilot-instructions.md',
  'doc/AI_RULES.md',
  '.github/pull_request_template.md',
];
const ignoredDirectories = new Set([
  '.git', '.idea', '.yarn', '.angular', '.cache',
  'node_modules', 'dist', 'coverage', 'build',
]);
const errors = [];
const anchors = new Map();
const linkPattern = /!?\[[^\]]*\]\(\s*(?:<([^>]+)>|([^\s)]+))(?:\s+["'][^)]*["'])?\s*\)/g;

function display(file) {
  return path.relative(root, file).split(path.sep).join('/');
}

function fail(file, message) {
  errors.push(`${display(file)}: ${message}`);
}

function isInside(directory, file) {
  const relative = path.relative(directory, file);
  return relative !== '..' && !relative.startsWith(`..${path.sep}`) && !path.isAbsolute(relative);
}

function markdownWithoutExamples(text, stripInlineCode = true) {
  let fence = null;
  return text.split('\n').map((line) => {
    const marker = line.match(/^\s{0,3}(`{3,}|~{3,})/);
    if (fence) {
      if (marker && marker[1][0] === fence[0] && marker[1].length >= fence.length &&
          line.slice(marker[0].length).trim() === '') {
        fence = null;
      }
      return '';
    }
    if (marker) {
      fence = marker[1];
      return '';
    }
    return stripInlineCode ? line.replace(/`+[^`\n]*`+/g, '') : line;
  }).join('\n');
}

function markdownAnchors(file) {
  if (anchors.has(file)) return anchors.get(file);
  const text = markdownWithoutExamples(fs.readFileSync(file, 'utf8'), false);
  const result = new Set([...text.matchAll(/<a\b[^>]*\sid=["']([^"']+)["'][^>]*>/gi)].map((match) => match[1]));
  const counts = new Map();
  for (const match of text.matchAll(/^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$/gm)) {
    const heading = match[1]
      .replace(/!?\[([^\]]*)\]\([^)]*\)/g, '$1')
      .replace(/<[^>]+>/g, '')
      .replace(/`+/g, '')
      .toLowerCase()
      .replace(/[^\p{L}\p{N}\p{M}\s_-]/gu, '')
      .replace(/\s/g, '-');
    const count = counts.get(heading) || 0;
    counts.set(heading, count + 1);
    result.add(count ? `${heading}-${count}` : heading);
  }
  anchors.set(file, result);
  return result;
}

function localLink(source, destination) {
  if (/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(destination)) return null;
  try {
    const hash = destination.indexOf('#');
    const beforeHash = hash < 0 ? destination : destination.slice(0, hash);
    const target = decodeURIComponent(beforeHash.split('?')[0]);
    const fragment = hash < 0 ? '' : decodeURIComponent(destination.slice(hash + 1));
    const file = target.startsWith('/')
      ? path.resolve(root, `.${target}`)
      : path.resolve(path.dirname(source), target || path.basename(source));
    return { file, fragment };
  } catch (error) {
    if (!(error instanceof URIError)) throw error;
    fail(source, `invalid link encoding: ${destination}`);
    return null;
  }
}

function checkLinks(file) {
  const text = markdownWithoutExamples(fs.readFileSync(file, 'utf8'));
  for (const match of text.matchAll(linkPattern)) {
    const destination = match[1] || match[2];
    const target = localLink(file, destination);
    if (!target) continue;
    if (!isInside(root, target.file)) {
      fail(file, `link escapes repository: ${destination}`);
      continue;
    }
    if (!fs.existsSync(target.file)) {
      fail(file, `broken local link: ${destination}`);
      continue;
    }
    if (!isInside(fs.realpathSync(root), fs.realpathSync(target.file))) {
      fail(file, `link escapes repository: ${destination}`);
      continue;
    }
    const stat = fs.statSync(target.file);
    if (!stat.isFile() && !stat.isDirectory()) {
      fail(file, `broken local link: ${destination}`);
      continue;
    }
    if (stat.isFile() && target.fragment && path.extname(target.file).toLowerCase() === '.md' &&
        !markdownAnchors(target.file).has(target.fragment)) {
      fail(file, `missing anchor in link: ${destination}`);
    }
  }
}

function checkMarkdownLinks(directory) {
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const file = path.join(directory, entry.name);
    if (entry.isDirectory() && !ignoredDirectories.has(entry.name)) {
      checkMarkdownLinks(file);
    } else if (entry.isFile() && path.extname(entry.name).toLowerCase() === '.md') {
      checkLinks(file);
    }
  }
}

function checkMetadata(file, directory) {
  const text = fs.readFileSync(file, 'utf8');
  const match = text.match(/^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/);
  if (!match) {
    fail(file, 'missing YAML front matter delimiters');
    return;
  }
  let metadata;
  try {
    metadata = yaml.load(match[1]);
  } catch (error) {
    if (!(error instanceof yaml.YAMLException)) throw error;
    fail(file, `invalid YAML front matter: ${error.message}`);
    return;
  }
  if (!metadata || typeof metadata !== 'object' || Array.isArray(metadata)) {
    fail(file, 'YAML front matter must be a mapping');
    return;
  }
  if (metadata.name !== directory) fail(file, `name must match directory '${directory}'`);
  if (typeof metadata.name !== 'string' || metadata.name.length > 64 ||
      !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(metadata.name)) {
    fail(file, 'name must be 1-64 lowercase letters or digits separated by single hyphens');
  }
  if (typeof metadata.description !== 'string' || !metadata.description.trim() ||
      metadata.description.length > 1024) {
    fail(file, 'description must be a nonempty string of at most 1024 characters');
  }
}

function checkIndex(skillFiles) {
  if (!fs.existsSync(indexFile)) {
    fail(indexFile, 'missing skill index');
    return;
  }
  const text = markdownWithoutExamples(fs.readFileSync(indexFile, 'utf8'));
  const section = text.match(/^## Available skills(?:\s.*)?\r?\n([\s\S]*?)(?=^##\s|$(?![\s\S]))/m);
  if (!section) {
    fail(indexFile, "missing 'Available skills' section");
    return;
  }
  const counts = new Map(skillFiles.map((file) => [file, 0]));
  for (const match of section[1].matchAll(linkPattern)) {
    const target = localLink(indexFile, match[1] || match[2]);
    if (!target || path.basename(target.file) !== 'SKILL.md') continue;
    if (!counts.has(target.file)) {
      fail(indexFile, `unknown skill: ${match[1] || match[2]}`);
      continue;
    }
    counts.set(target.file, counts.get(target.file) + 1);
  }
  for (const [file, count] of counts) {
    if (count !== 1) fail(indexFile, `${path.basename(path.dirname(file))} must be listed exactly once (found ${count})`);
  }
}

if (!fs.existsSync(skillsDirectory) || !fs.statSync(skillsDirectory).isDirectory()) {
  fail(skillsDirectory, 'missing skills directory');
} else {
  const skillFiles = [];
  for (const entry of fs.readdirSync(skillsDirectory, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    const file = path.join(skillsDirectory, entry.name, 'SKILL.md');
    if (!fs.existsSync(file) || !fs.statSync(file).isFile()) {
      fail(file, 'missing SKILL.md');
      continue;
    }
    skillFiles.push(file);
    checkMetadata(file, entry.name);
  }
  if (!skillFiles.length) fail(skillsDirectory, 'no skills found');
  checkIndex(skillFiles);
  for (const file of [indexFile, sharedFile, ...skillFiles]) {
    if (!fs.existsSync(file) || !fs.statSync(file).isFile()) {
      fail(file, 'missing documentation file');
    }
  }
}

for (const relative of canonicalDocs) {
  const file = path.join(root, relative);
  if (!fs.existsSync(file) || !fs.lstatSync(file).isFile()) {
    fail(file, 'missing canonical AI documentation file');
  } else if (!isInside(fs.realpathSync(root), fs.realpathSync(file))) {
    fail(file, 'canonical AI documentation file escapes repository');
  }
}
if (fs.existsSync(root) && fs.statSync(root).isDirectory()) {
  checkMarkdownLinks(root);
}

if (errors.length) {
  for (const error of errors) console.error(`[FAIL] ${error}`);
  console.error(`Skill validation failed with ${errors.length} issue(s).`);
  process.exitCode = 1;
} else {
  console.log('Skill validation passed.');
}
