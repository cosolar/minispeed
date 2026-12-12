/**
 * 轻量 ZIP 打包（store 模式，无压缩），用于多文件 / 文件夹上传。
 * 不依赖第三方库：目录结构随条目路径保留，上传时仍是单个文件，
 * 因此可以复用现有的分片、断点续传与秒传能力。
 */

const CRC_TABLE = (() => {
  const table = new Uint32Array(256)
  for (let i = 0; i < 256; i += 1) {
    let c = i
    for (let k = 0; k < 8; k += 1) {
      c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1
    }
    table[i] = c >>> 0
  }
  return table
})()

function crc32Update(crc, bytes) {
  let value = crc
  for (let i = 0; i < bytes.length; i += 1) {
    value = CRC_TABLE[(value ^ bytes[i]) & 0xff] ^ (value >>> 8)
  }
  return value >>> 0
}

async function crc32OfBlob(blob, onProgress) {
  let crc = 0xffffffff
  let read = 0
  if (blob.stream) {
    const reader = blob.stream().getReader()
    for (;;) {
      // eslint-disable-next-line no-await-in-loop
      const { done, value } = await reader.read()
      if (done) break
      crc = crc32Update(crc, value)
      read += value.length
      if (onProgress) onProgress(read, blob.size)
    }
  } else {
    const buffer = await blob.arrayBuffer()
    crc = crc32Update(crc, new Uint8Array(buffer))
  }
  return (crc ^ 0xffffffff) >>> 0
}

function u16(value) {
  return [value & 0xff, (value >>> 8) & 0xff]
}

function u32(value) {
  return [value & 0xff, (value >>> 8) & 0xff, (value >>> 16) & 0xff, (value >>> 24) & 0xff]
}

function dosDateTime(timestamp) {
  const date = new Date(timestamp || Date.now())
  const time =
    (date.getHours() << 11) | (date.getMinutes() << 5) | Math.floor(date.getSeconds() / 2)
  const day =
    ((Math.max(1980, date.getFullYear()) - 1980) << 9) |
    ((date.getMonth() + 1) << 5) |
    date.getDate()
  return { time, day }
}

function safePath(path) {
  return String(path || '')
    .replace(/\\/g, '/')
    .split('/')
    .filter((part) => part && part !== '.' && part !== '..')
    .join('/')
}

function uniquePath(path, used) {
  if (!used.has(path)) {
    used.add(path)
    return path
  }
  const dot = path.lastIndexOf('.')
  const base = dot > 0 ? path.slice(0, dot) : path
  const ext = dot > 0 ? path.slice(dot) : ''
  let index = 2
  let candidate = `${base} (${index})${ext}`
  while (used.has(candidate)) {
    index += 1
    candidate = `${base} (${index})${ext}`
  }
  used.add(candidate)
  return candidate
}

/**
 * 把多个 File 打成一个 ZIP Blob。
 * @param {{file: File, path: string}[]} entries
 * @param {(done: number, total: number) => void} [onProgress]
 * @returns {Promise<Blob>}
 */
export async function buildZip(entries, onProgress) {
  const encoder = new TextEncoder()
  const used = new Set()
  const prepared = []
  let totalBytes = 0

  for (const entry of entries) {
    const path = uniquePath(safePath(entry.path || entry.file.name), used)
    // eslint-disable-next-line no-await-in-loop
    const crc = await crc32OfBlob(entry.file)
    prepared.push({ path, file: entry.file, crc })
    totalBytes += entry.file.size
    if (onProgress) onProgress(prepared.length, entries.length)
  }

  const parts = []
  const central = []
  let offset = 0

  for (const item of prepared) {
    if (item.file.size > 0xffffffff) {
      throw new Error('单个文件超过 4GB，无法打包，请分开上传')
    }
    const name = encoder.encode(item.path)
    const { time, day } = dosDateTime(item.file.lastModified)
    const crc = item.crc

    const local = new Uint8Array([
      ...u32(0x04034b50),
      ...u16(20),
      ...u16(0x0800),
      ...u16(0),
      ...u16(time),
      ...u16(day),
      ...u32(crc),
      ...u32(item.file.size),
      ...u32(item.file.size),
      ...u16(name.length),
      ...u16(0),
      ...name,
    ])
    parts.push(local, item.file)

    central.push({
      name,
      crc,
      size: item.file.size,
      time,
      day,
      offset,
    })
    offset += local.length + item.file.size
  }

  const centralParts = []
  let centralSize = 0
  for (const item of central) {
    const header = new Uint8Array([
      ...u32(0x02014b50),
      ...u16(20),
      ...u16(20),
      ...u16(0x0800),
      ...u16(0),
      ...u16(item.time),
      ...u16(item.day),
      ...u32(item.crc),
      ...u32(item.size),
      ...u32(item.size),
      ...u16(item.name.length),
      ...u16(0),
      ...u16(0),
      ...u16(0),
      ...u16(0),
      ...u32(0),
      ...u32(item.offset),
      ...item.name,
    ])
    centralParts.push(header)
    centralSize += header.length
  }

  const end = new Uint8Array([
    ...u32(0x06054b50),
    ...u16(0),
    ...u16(0),
    ...u16(central.length),
    ...u16(central.length),
    ...u32(centralSize),
    ...u32(offset),
    ...u16(0),
  ])

  const blob = new Blob([...parts, ...centralParts, end], { type: 'application/zip' })
  return { blob, totalBytes }
}

export function zipFileName(prefix = '极简快传') {
  const now = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${prefix}-${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}-${pad(now.getHours())}${pad(now.getMinutes())}.zip`
}
