import { readdir, readFile, stat } from 'node:fs/promises'
import path from 'node:path'
import process from 'node:process'

const root = process.cwd()
const ignoredDirectories = new Set(['.git', '.vitepress', 'node_modules'])
const markdownImagePattern = /!\[[^\]]*\]\(([^)]+)\)/g
const htmlImagePattern = /<img\b[^>]*\bsrc=["']([^"']+)["'][^>]*>/gi
const markdownLinkPattern = /(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+["'][^"']*["'])?\)/g

// Directories/files temporarily excluded from strict agent.md Markdown lint
// until their dedicated cleanup passes are scheduled.
const markdownLintExcludes = [
  'agent.md',
  'web.md',
  'travel/',
  'docs/'
]

const navigationTargets = [
  'travel/青岛.md',
  'travel/洛阳.md',
  'travel/银川.md',
  'travel/江西.md',
  'travel/山西（上）.md',
  'travel/山西（下）.md',
  'travel/万宁.md',
  'travel/义乌&横店.md',
  'travel/长江.md',
  'launch/Bootstrap.md',
  'launch/Environment.md',
  'launch/Proxy.md',
  'launch/Zsh.md',
  'launch/windows/index.md',
  'launch/windows/Basic/Windows.md',
  'launch/windows/program/PotPlayer.md',
  'daily/营养元素.md',
  'games/steam.md',
  'web.md',
  'games/mahjong/牌效率.md',
  'games/mahjong/实战策略.md',
  'games/mahjong/星野Poteto/01-面子、搭子、数牌.md',
  'games/mahjong/星野Poteto/02-字牌、序盘处理.md',
  'games/mahjong/星野Poteto/03-对子处理.md',
  'games/mahjong/星野Poteto/04-向听数、有效牌、五种听牌型.md',
  'games/mahjong/星野Poteto/05-对子复合型、补强牌.md',
  'games/mahjong/星野Poteto/06-两嵌(135)、四连型(3456).md',
  'games/mahjong/星野Poteto/07-中膨型(3445)、亚两面(3345).md',
  'games/mahjong/星野Poteto/08-螺丝型(3444).md',
  'games/mahjong/星野Poteto/09-跳张型(1345).md',
  'games/mahjong/星野Poteto/10-五组理论、一向听集中理论.md',
  'games/mahjong/星野Poteto/11-有效牌重复.md'
]

// Matches VitePress (@mdit-vue/shared) slugify implementation
const rControl = /[\u0000-\u001f]/g
const rSpecial = /[\s~`!@#$%^&*()\-_+=[\]{}|\\;:"'“”‘’<>,.?/]+/g
const rCombining = /[\u0300-\u036F]/g

function slugify(str) {
  return str
    .normalize('NFKD')
    .replace(rCombining, '')
    .replace(rControl, '')
    .replace(rSpecial, '-')
    .replace(/-{2,}/g, '-')
    .replace(/^-+|-+$/g, '')
    .replace(/^(\d)/, '_$1')
    .toLowerCase()
}

function stripInlineMarkdownForSlug(headingText) {
  return headingText
    .replace(/\s+#+\s*$/, '')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/__([^_]+)__/g, '$1')
    .replace(/\*([^*]+)\*/g, '$1')
    .replace(/_([^_]+)_/g, '$1')
    .trim()
}

function extractHeadingSlugs(content) {
  const slugs = new Set()
  const counts = new Map()
  const lines = content.split(/\r?\n/)
  let fence = null

  for (const line of lines) {
    const fenceMatch = line.match(/^\s*(`{3,}|~{3,})/)
    if (fenceMatch) {
      const marker = fenceMatch[1][0]
      if (!fence) fence = marker
      else if (fence === marker) fence = null
      continue
    }
    if (fence) continue

    const headingMatch = line.match(/^#{1,6}\s+(.+)$/)
    if (!headingMatch) continue

    let rawHeading = headingMatch[1].trim()
    const customIdMatch = rawHeading.match(/\s+\{#([^}]+)\}\s*$/)
    let baseSlug
    if (customIdMatch) {
      baseSlug = customIdMatch[1].trim()
    } else {
      baseSlug = slugify(stripInlineMarkdownForSlug(rawHeading))
    }

    let slug = baseSlug
    if (counts.has(baseSlug)) {
      let idx = counts.get(baseSlug)
      while (slugs.has(`${baseSlug}-${idx}`)) idx += 1
      slug = `${baseSlug}-${idx}`
      counts.set(baseSlug, idx + 1)
    } else {
      counts.set(baseSlug, 1)
    }
    slugs.add(slug)
  }

  return slugs
}

function stripFencedCodeBlocks(content) {
  const lines = content.split(/\r?\n/)
  const kept = []
  let fence = null

  for (const line of lines) {
    const fenceMatch = line.match(/^\s*(`{3,}|~{3,})/)
    if (fenceMatch) {
      const marker = fenceMatch[1][0]
      if (!fence) fence = marker
      else if (fence === marker) fence = null
      kept.push('')
      continue
    }
    kept.push(fence ? '' : line)
  }
  return kept.join('\n')
}

function isLintExcluded(relPath) {
  const normalized = relPath.split(path.sep).join('/')
  return markdownLintExcludes.some((rule) =>
    rule.endsWith('/') ? normalized.startsWith(rule) : normalized === rule
  )
}

function lintMarkdown(relPath, content) {
  const issues = []
  const lines = content.split(/\r?\n/)
  let fence = null
  let inFrontmatter = lines[0] === '---'
  let inHtmlBlock = false

  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i]
    const lineNo = i + 1

    if (inFrontmatter) {
      if (i > 0 && line === '---') inFrontmatter = false
      continue
    }

    const fenceMatch = line.match(/^\s*(`{3,}|~{3,})/)
    if (fenceMatch) {
      const marker = fenceMatch[1][0]
      if (!fence) fence = marker
      else if (fence === marker) fence = null
      continue
    }
    if (fence) continue

    if (/^\s*<(style|script|table|div)\b/i.test(line)) {
      if (!/<\/(style|script|table|div)>/i.test(line)) inHtmlBlock = true
      continue
    }
    if (inHtmlBlock) {
      if (/<\/(style|script|table|div)>/i.test(line)) inHtmlBlock = false
      continue
    }

    // Rule 1: unordered lists use '-' rather than '*'
    if (/^\s*\*\s+/.test(line)) {
      issues.push(`${relPath}:${lineNo}: unordered list uses '*' instead of '-'`)
    }

    // Rule 2: MD030 single space after list marker
    if (/^\s*(?:-|\d+\.)\s{2,}\S/.test(line)) {
      issues.push(`${relPath}:${lineNo}: MD030 extra spaces after list marker`)
    }

    // Rule 3: MD022 blanks around headings
    if (/^#{1,6}\s+/.test(line)) {
      if (i > 0 && lines[i - 1].trim() !== '') {
        issues.push(`${relPath}:${lineNo}: MD022 missing blank line before heading`)
      }
      if (i + 1 < lines.length && lines[i + 1].trim() !== '') {
        issues.push(`${relPath}:${lineNo}: MD022 missing blank line after heading`)
      }
    }

    // Rule 4: MD060 compact table pipes (no padding spaces adjacent to '|')
    if (/^\|.*\|$/.test(line.trim())) {
      const trimmed = line.trim()
      if (/\|\s+|\s+\|/.test(trimmed)) {
        issues.push(`${relPath}:${lineNo}: MD060 table should use compact pipe style (|cell|)`)
      }
    }
  }

  return issues
}

async function walk(directory) {
  const entries = await readdir(directory, { withFileTypes: true })
  const files = []

  for (const entry of entries) {
    if (ignoredDirectories.has(entry.name)) continue

    const fullPath = path.join(directory, entry.name)
    if (entry.isDirectory()) {
      files.push(...await walk(fullPath))
    } else if (entry.isFile() && entry.name.endsWith('.md')) {
      files.push(fullPath)
    }
  }

  return files
}

function isRemoteReference(reference) {
  return /^(?:[a-z]+:)?\/\//i.test(reference) || reference.startsWith('data:') || reference.startsWith('mailto:')
}

function normalizeReference(rawReference) {
  let reference = rawReference.trim()

  if (reference.startsWith('<') && reference.endsWith('>')) {
    reference = reference.slice(1, -1)
  }

  const titleMatch = reference.match(/^(.*?)(?:\s+["'][^"']*["'])$/)
  if (titleMatch) reference = titleMatch[1]

  reference = reference.split('#', 1)[0].split('?', 1)[0]

  try {
    return decodeURIComponent(reference)
  } catch {
    return reference
  }
}

async function exists(filePath) {
  try {
    return (await stat(filePath)).isFile()
  } catch {
    return false
  }
}

const errors = []
const markdownFiles = await walk(root)
const fileContents = new Map()
const fileSlugs = new Map()

for (const markdownFile of markdownFiles) {
  const content = await readFile(markdownFile, 'utf8')
  fileContents.set(markdownFile, content)
  fileSlugs.set(markdownFile, extractHeadingSlugs(content))
}

let checkedImages = 0
let checkedAnchors = 0
let lintedFiles = 0

for (const markdownFile of markdownFiles) {
  const relPath = path.relative(root, markdownFile)
  const content = fileContents.get(markdownFile)
  const cleanContent = stripFencedCodeBlocks(content)

  const references = [
    ...cleanContent.matchAll(markdownImagePattern),
    ...cleanContent.matchAll(htmlImagePattern)
  ].map((match) => match[1])

  for (const rawReference of references) {
    const reference = normalizeReference(rawReference)
    if (!reference || isRemoteReference(reference)) continue

    checkedImages += 1
    const resolvedPath = reference.startsWith('/')
      ? path.join(root, reference)
      : path.resolve(path.dirname(markdownFile), reference)

    if (!await exists(resolvedPath)) {
      errors.push(`${relPath}: missing image ${rawReference}`)
    }
  }

  // Validate internal #anchor and relative .md#anchor links
  for (const match of cleanContent.matchAll(markdownLinkPattern)) {
    const rawHref = match[1].trim()
    if (!rawHref || isRemoteReference(rawHref) || !rawHref.includes('#')) continue

    const [rawTarget, rawAnchor] = rawHref.split('#')
    if (!rawAnchor) continue

    let decodedAnchor = rawAnchor
    try {
      decodedAnchor = decodeURIComponent(rawAnchor)
    } catch {
      // keep rawAnchor
    }

    let targetFile = markdownFile
    if (rawTarget) {
      let decodedTarget = rawTarget
      try {
        decodedTarget = decodeURIComponent(rawTarget)
      } catch {
        // keep rawTarget
      }

      if (!decodedTarget.endsWith('.md')) continue

      targetFile = decodedTarget.startsWith('/')
        ? path.join(root, decodedTarget)
        : path.resolve(path.dirname(markdownFile), decodedTarget)

      if (!fileSlugs.has(targetFile)) {
        errors.push(`${relPath}: broken link target ${rawHref}`)
        continue
      }
    }

    checkedAnchors += 1
    const slugs = fileSlugs.get(targetFile)
    if (!slugs.has(decodedAnchor)) {
      errors.push(`${relPath}: broken anchor #${decodedAnchor} (in ${rawHref})`)
    }
  }

  // Run agent.md Markdown lint on active maintained docs
  if (!isLintExcluded(relPath)) {
    lintedFiles += 1
    errors.push(...lintMarkdown(relPath, content))
  }
}

for (const target of navigationTargets) {
  if (!await exists(path.join(root, target))) {
    errors.push(`navigation target does not exist: ${target}`)
  }
}

if (errors.length > 0) {
  console.error('Content validation failed:')
  for (const error of errors) console.error(`- ${error}`)
  process.exitCode = 1
} else {
  console.log(
    `Content validation passed: ${markdownFiles.length} Markdown files, ${checkedImages} local images, ${checkedAnchors} internal anchors, ${lintedFiles} linted docs, ${navigationTargets.length} navigation targets.`
  )
}
