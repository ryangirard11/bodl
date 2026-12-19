// BYB-SaveState stats relay: the stats reporter on each player's PC posts a finished game here, and this saves it
// in MongoDB. The MongoDB password lives only in this web app's settings (environment variables), never in the zip.
//
// Environment variables (set them in Vercel > Project > Settings > Environment Variables):
//   MONGODB_URI         the connection string from MongoDB Atlas (mongodb+srv://user:password@cluster.../)
//   MONGODB_DB          the database name, e.g. byb
//   MONGODB_COLLECTION  the collection name, e.g. games
//   LEAGUE_KEY          any long random word; the same one goes in report_settings.txt as key=
//
// The reporter sends: {"key": "...", "reportedBy": "<coach name>", "game": {<the Game record>}}
// Answers {"ok": true, "result": "new" | "confirmed" | "repeat", "gameId": "..."} or {"ok": false, "error": "..."}.
// Both coaches report the same game with the same GameID (it is made from numbers both games share), so a game is
// saved once; the second coach's report adds their name to "Reported By" and sets "Confirmed" to true.
const { MongoClient } = require('mongodb');
const crypto = require('crypto');

let clientPromise = null;
function collection() {
  if (!clientPromise) clientPromise = new MongoClient(process.env.MONGODB_URI, { maxPoolSize: 3 }).connect();
  return clientPromise.then(async (c) => {
    const col = c.db(process.env.MONGODB_DB || 'byb').collection(process.env.MONGODB_COLLECTION || 'games');
    if (!collection.indexed) { await col.createIndex({ GameID: 1 }, { unique: true }); collection.indexed = true; }
    return col;
  });
}

function sameKey(a, b) {
  const x = crypto.createHash('sha256').update(String(a)).digest();
  const y = crypto.createHash('sha256').update(String(b)).digest();
  return crypto.timingSafeEqual(x, y);
}

// only plain data with ordinary field names (no "$..." or dotted names), not too deep
function clean(v, depth = 0) {
  if (depth > 6) return false;
  if (v === null || ['string', 'number', 'boolean'].includes(typeof v)) return typeof v !== 'string' || v.length <= 200;
  if (Array.isArray(v)) return v.length <= 100 && v.every((x) => clean(x, depth + 1));
  if (typeof v === 'object') {
    const keys = Object.keys(v);
    return keys.length <= 60 && keys.every((k) => k.length <= 40 && !k.startsWith('$') && !k.includes('.') && clean(v[k], depth + 1));
  }
  return false;
}

async function readBody(req) {
  if (req.body && typeof req.body === 'object') return req.body;
  if (typeof req.body === 'string') return JSON.parse(req.body);
  const chunks = []; let size = 0;
  for await (const c of req) { size += c.length; if (size > 200000) throw new Error('too big'); chunks.push(c); }
  return JSON.parse(Buffer.concat(chunks).toString('utf8'));
}

async function handler(req, res) {
  const reply = (code, obj) => { res.statusCode = code; res.setHeader('Content-Type', 'application/json'); res.end(JSON.stringify(obj)); };
  if (req.method === 'GET') return reply(200, { ok: true, result: 'BYB-SaveState stats relay is running' });
  if (req.method !== 'POST') return reply(405, { ok: false, error: 'POST only' });
  let body;
  try { body = await readBody(req); } catch { return reply(400, { ok: false, error: 'not JSON' }); }
  if (!process.env.LEAGUE_KEY || !sameKey(body.key || '', process.env.LEAGUE_KEY)) return reply(403, { ok: false, error: 'wrong league key' });
  const g = body.game;
  if (!g || typeof g !== 'object' || !clean(g)) return reply(400, { ok: false, error: 'bad game record' });
  if (!/^[0-9A-F]{12}$/.test(g.GameID || '')) return reply(400, { ok: false, error: 'bad GameID' });
  for (const k of ['Away Coach ID', 'Home Coach ID', 'Home Coach Stats', 'Away Coach Stats']) {
    if (!(k in g)) return reply(400, { ok: false, error: 'missing ' + k });
  }
  const by = String(body.reportedBy || '').slice(0, 40);
  try {
    const col = await collection();
    const doc = { ...g, 'Reported By': by ? [by] : [], Confirmed: false, Received: new Date() };
    try {
      await col.insertOne(doc);
      return reply(200, { ok: true, result: 'new', gameId: g.GameID });
    } catch (e) {
      if (e.code !== 11000) throw e;   // 11000 = this GameID is already saved
    }
    const old = await col.findOne({ GameID: g.GameID }, { projection: { 'Reported By': 1 } });
    if (by && !(old['Reported By'] || []).includes(by)) {
      await col.updateOne({ GameID: g.GameID }, { $addToSet: { 'Reported By': by }, $set: { Confirmed: true } });
      return reply(200, { ok: true, result: 'confirmed', gameId: g.GameID });
    }
    return reply(200, { ok: true, result: 'repeat', gameId: g.GameID });
  } catch (e) {
    console.error(e);
    return reply(500, { ok: false, error: 'database problem, will try again' });
  }
}

module.exports = handler;
module.exports.handler = handler;
