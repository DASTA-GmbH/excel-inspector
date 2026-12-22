/* Browser ES module · inspect an XLSX ArrayBuffer without changing it. */
/* DASTA GmbH · Apache-2.0. Read only the XML needed for the four supported checks. */
'use strict';
const inspector = (() => {
  const mi = 1024 * 1024;
  const text = new TextDecoder('utf-8', { fatal: true });
  function check(condition) { if (!condition) throw new Error('Unsupported or incomplete XLSX'); }
  const crcTable = Uint32Array.from({ length: 256 }, (_, n) => {
    for (let b = 0; b < 8; b++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1;
    return n >>> 0;
  });
  function crc(data) {
    let n = 0xffffffff;
    for (const byte of data) n = crcTable[(n ^ byte) & 255] ^ (n >>> 8);
    return (n ^ 0xffffffff) >>> 0;
  }
  async function inflate(data, size) {
    const stream = new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
    const reader = stream.getReader(), out = new Uint8Array(size);
    let at = 0;
    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        check(at + value.length <= size);
        out.set(value, at);
        at += value.length;
      }
    } finally { await reader.cancel(); }
    check(at === size);
    return out;
  }

  function archive(bytes) {
    check(bytes.byteLength <= 10 * mi);
    const view = new DataView(bytes);
    const u16 = i => view.getUint16(i, true), u32 = i => view.getUint32(i, true);
    let end = bytes.byteLength - 22;
    while (end >= Math.max(0, bytes.byteLength - 65557) && u32(end) !== 0x06054b50) end--;
    check(end >= 0 && u32(end) === 0x06054b50 && end + 22 + u16(end+20) === bytes.byteLength);
    const n = u16(end+10);
    check(u32(end+4) === 0 && u16(end+8) === n && n <= 1024);
    let p = u32(end+16), total = 0;
    check(p + u32(end+12) === end);
    const dir = new Map();
    for (let i=0; i<n; i++) {
      check(u32(p) === 0x02014b50 && !(u16(p+8) & 1));
      const method = u16(p+10), length = u32(p+20), size = u32(p+24);
      const name = text.decode(new Uint8Array(bytes,p+46,u16(p+28)));
      check(!dir.has(name) && !/vbaproject|threadedcomment/i.test(name));
      total += size;
      check(size <= 8*mi && total <= 32*mi && [0,8].includes(method));
      const offset = u32(p+42);
      check(u32(offset) === 0x04034b50 && u16(offset+8) === method);
      const start = offset+30+u16(offset+26)+u16(offset+28);
      check(start+length <= u32(end+16));
      check(text.decode(new Uint8Array(bytes,offset+30,u16(offset+26))) === name);
      dir.set(name,{ method, start, length, size, hash: u32(p+16) });
      p += 46+u16(p+28)+u16(p+30)+u16(p+32);
    }
    check(p === end);
    async function xml(name) {
      check(dir.has(name));
      const { method, start, length, size, hash } = dir.get(name);
      const packed = new Uint8Array(bytes, start, length);
      const data = method ? await inflate(packed, size) : packed;
      check(data.byteLength === size && crc(data) === hash);
      const source = text.decode(data);
      check(!/<!DOCTYPE|<!ENTITY/i.test(source));
      const doc = new DOMParser().parseFromString(source, 'application/xml');
      check(!doc.querySelector('parsererror'));
      return doc.documentElement;
    }
    return { xml, dir };
  }

  const sheetNS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main';
  const relNS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships';
  const pkgNS = 'http://schemas.openxmlformats.org/package/2006/relationships';
  const attr = (node,key) => node.getAttribute(key);
  function children(parent, name, ns=sheetNS) {
    return Array.from(parent.children).filter(e=>e.localName === name && e.namespaceURI === ns);
  }
  function only(nodes) { check(nodes.length === 1); return nodes[0]; }
  function hidden(e) {
    const flag = attr(e,'hidden') ?? '0';
    check(['0','false','true','1'].includes(flag));
    return flag === 'true' || flag === '1';
  }
  function column(n) {
    check(Number.isInteger(n) && n > 0 && n <= 16384);
    let s = '';
    while (n) { n--; s = String.fromCharCode(65+n%26) + s; n = Math.floor(n/26); }
    return s;
  }
  async function scan(bytes) {
    const { xml, dir } = archive(bytes);
    async function relations(path) {
      const folder = path.slice(0,path.lastIndexOf('/')+1), index = new Map();
      const file = folder+'_rels/'+path.slice(folder.length)+'.rels';
      if (!dir.has(file)) return index;
      const root = await xml(file);
      check(root.namespaceURI === pkgNS && root.localName === 'Relationships');
      for (const e of children(root,'Relationship',pkgNS)) {
        const kind = attr(e,'Type').split('/').pop(), id = attr(e,'Id');
        check(id && !index.has(id) && kind.toLowerCase() !== 'threadedcomment');
        if (!['comments','worksheet'].includes(kind)) continue;
        check((attr(e,'TargetMode') ?? 'Internal') === 'Internal');
        const target = attr(e,'Target');
        check(target && !target.includes(':') && !target.includes('\\') && !target.startsWith('//'));
        const url = new URL(target,'https://xlsx.invalid/'+folder);
        const part = url.pathname.slice(1);
        check(url.hostname === 'xlsx.invalid' && !url.search && !url.hash && part.startsWith('xl/') && dir.has(part));
        index.set(id,{ kind, part });
      }
      return index;
    }
    const types = Array.from((await xml('[Content_Types].xml')).children);
    check(types.some(e=>attr(e,'PartName') === '/xl/workbook.xml' && attr(e,'ContentType') === 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml'));
    const book = await xml('xl/workbook.xml'), paths = await relations('xl/workbook.xml');
    check(book.localName === 'workbook' && book.namespaceURI === sheetNS);
    const sheets = children(only(children(book,'sheets')),'sheet');
    check(sheets.length > 0 && sheets.length <= 100);
    const findings = [], seen = new Set(), comments = new Set();
    for (const [i, sheet] of sheets.entries()) {
      function add(kind, location) {
        check(findings.length < 5000);
        findings.push({sheet:i+1,kind,location});
      }
      const state = attr(sheet,'state') ?? 'visible';
      check(['visible','hidden','veryHidden'].includes(state));
      if (state !== 'visible') add('sheet',state);
      const {kind,part} = paths.get(sheet.getAttributeNS(relNS,'id'));
      check(kind === 'worksheet' && !seen.has(part));
      seen.add(part);
      const root = await xml(part);
      check(root.localName === 'worksheet' && root.namespaceURI === sheetNS);
      for (const cols of children(root,'cols')) {
        for (const col of children(cols,'col')) if (hidden(col)) {
          const a = Number(attr(col,'min')), b = Number(attr(col,'max'));
          check(a <= b);
          add('columns',column(a)+':'+column(b));
        }
      }
      for (const row of children(only(children(root,'sheetData')),'row')) if (hidden(row)) {
        const n = Number(attr(row,'r'));
        check(Number.isInteger(n) && n > 0 && n <= 1048576);
        add('row',String(n));
      }
      for (const link of (await relations(part)).values()) {
        if (link.kind !== 'comments') continue;
        check(!comments.has(link.part));
        comments.add(link.part);
        const root = await xml(link.part);
        check(root.localName === 'comments' && root.namespaceURI === sheetNS);
        for (const cell of children(only(children(root,'commentList')),'comment')) {
          const ref = attr(cell,'ref');
          check(/^[A-Z]{1,3}[1-9][0-9]{0,6}$/.test(ref));
          add('note',ref);
        }
      }
    }
    for (const p of types) if (attr(p,'ContentType')?.endsWith('spreadsheetml.comments+xml')) {
      check(comments.has(attr(p,'PartName').replace(/^\//,'')));
    }
    return {sheets:sheets.length,findings};
  }
  async function inspect(bytes) {
    try { return await scan(bytes); }
    catch { throw new Error('Unsupported or incomplete XLSX'); }
  }
  return Object.freeze({inspect});
})();

export const inspect = inspector.inspect;
