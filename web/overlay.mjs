// 神廟浮窗：讀一張截圖 → 用解算器辨識和解算 → 把結果畫成可以疊在遊戲上的圖。
// 辨識、解算、圖案都來自 vendor/poe2-temple-tw（MPL-2.0），這裡只負責餵圖和畫面。
import { initial, medallionUse, roomMedallions } from './state.mjs'
import { atziriDoor, linked, reachable, royalAtRisk, tile } from './engine.mjs'
import { artwork, glyph, medal, roman, tileArt } from './icons.mjs'
import { roomsToRun } from './visits.mjs'
import { bossRoute, calculatePlan, doorRooms, doorsNeed } from './rush.mjs'
import { spareMedallion } from './wishes.mjs'
import { imageData } from './capture-match.mjs'
import { readGround } from './capture-board.mjs'
import { applyCapture } from './capture-state.mjs'
import { canMark, planEncounter } from './encounters.mjs'
import { inGameName, inGameText, medalName, medalWait } from './names.mjs'

const strategyNames = { rush: '阿茲里的速通', farm: '完整神廟', smithies: '黃金熔爐' }
const storageKey = 'temple-solver-v1'
const overlay = document.querySelector('#overlay')
const modal = document.querySelector('#modal')
const wait = (ms) => new Promise((done) => setTimeout(done, ms))
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])
const settings = await (await fetch('./settings.json')).json()

let reading = null
let plan = null
let failure = null
let picture = null // 截圖的像素，找玩家站在哪一格用
let player = null // 0–80 是盤面格子，入口的圓圈是 gate，沒看到綠色小人是 null
const gate = 81

// 解算器用 Worker 做辨識和解算。這裡只是先看一眼結果，拿盤面座標和擺放順序。
const NativeWorker = window.Worker
window.Worker = class extends NativeWorker {
  constructor(url, options) {
    super(url, options)
    const kind = String(url).includes('capture-worker') ? 'capture' : 'plan'
    this.addEventListener('message', ({ data }) => {
      if (kind === 'plan') {
        plan = data
        return
      }
      if (data.error) {
        failure = data.error
        return
      }
      if (data.board) seePlayer(data)
      reading = { ...data, doubtful: [...data.uncertain], unread: data.hand?.items.filter((c) => !c).length ?? 0 }
      // 解算器會停下來請人確認看不清楚的格子。浮窗不能點，所以用它最好的猜測，另外在畫面上提醒。
      data.uncertain.length = 0
      if (data.hand) {
        const keep = data.hand.items.map(Boolean)
        data.hand.positions = data.hand.positions?.filter((_, i) => keep[i])
        data.hand.items = data.hand.items.filter(Boolean)
      }
      if (data.rewards) {
        const keep = data.rewards.items.map(Boolean)
        reading.unread += keep.filter((k) => !k).length
        data.rewards.positions = data.rewards.positions?.filter((_, i) => keep[i])
        data.rewards.items = data.rewards.items.filter(Boolean)
      }
      if (data.inventory) {
        data.inventory.items = data.inventory.items.filter(Boolean)
        data.inventory.partial = false // 解算器懷疑沒拍完整時會整批丟掉；遊戲的聖徽欄一直都在畫面上，讀到幾個算幾個
      }
    })
  }
}

const centerOf = ({ x, y, dx, dy }, i) => {
  const [row, col] = i === gate ? [9, 4] : [Math.floor(i / 9), i % 9]
  return [x + (col - row) * dx, y + (col + row) * dy]
}

// 盤面上的綠色小人是玩家的位置。他會蓋住腳下那一格，所以把他塗掉再讀一次
function seePlayer({ board, geometry, uncertain }) {
  const { w, h, pixels } = picture
  const { dx, dy } = geometry
  let most = 0.35
  for (let i = 0; i <= gate; i++) {
    const [x, y] = centerOf(geometry, i)
    if (x < dx * 0.3 || y < dx * 0.6 || x + dx * 0.3 >= w || y + dx * 0.1 >= h) continue
    let green = 0
    let count = 0
    for (let row = Math.round(y - dx * 0.44); row <= y - dx * 0.12; row++)
      for (let col = Math.round(x - dx * 0.1); col <= x + dx * 0.1; col++, count++) {
        const k = 4 * (row * w + col)
        if (pixels[k + 1] > pixels[k] + 8 && pixels[k + 1] > pixels[k + 2] + 35) green++
      }
    if (green / count > most) [most, player] = [green / count, i]
  }
  if (player === null || player === gate) return
  const [x, y] = centerOf(geometry, player)
  const [left, right] = [Math.round(x - dx * 0.24), Math.round(x + dx * 0.24)]
  for (let row = Math.round(y - dx * 0.6); row <= y + dx * 0.12; row++)
    for (let col = left + 1; col < right; col++)
      for (let c = 0; c < 3; c++) {
        const [a, b] = [pixels[4 * (row * w + left) + c], pixels[4 * (row * w + right) + c]]
        pixels[4 * (row * w + col) + c] = a + ((b - a) * (col - left)) / (right - left)
      }
  const ground = readGround(imageData({ width: w, height: h, data: pixels }), x, y, dx, dy)
  if (ground) board[player] = ground
  else if (!board[player]) board[player] = { id: 'path', t: 1, mask: 15 } // 是房間但圖示被擋住：你已經在裡面，當成走得通就好
  if (uncertain.includes(player)) uncertain.splice(uncertain.indexOf(player), 1)
}

const start = {
  ...initial(),
  rush: settings.strategy === 'rush',
  smithies: settings.strategy === 'smithies',
  ...Object.fromEntries(['atlasReady', 'progress', 'prerogative'].map((k) => [k, !!settings.atlas?.[k]])),
}
localStorage.setItem(storageKey, JSON.stringify(start))
await import('./app.mjs')
const saved = () => JSON.parse(localStorage.getItem(storageKey))

async function until(test, limit) {
  const end = performance.now() + limit
  for (;;) {
    const value = test()
    if (value || performance.now() > end) return value
    await wait(15)
  }
}

function toast(title, lines) {
  const size = innerHeight / 1080
  overlay.innerHTML = `<section class="ovPanel ovToast" style="right:${settings.panel.right * size}px;top:${settings.panel.top * size}px;transform:scale(${size})">
    <h2>${esc(title)}</h2>${lines.map((l) => '<p>' + esc(l) + '</p>').join('')}</section>`
  overlay.classList.add('ready')
}

const foot = `放完一張按 ${esc(settings.hotkey)} 更新，沒有變化就會關閉` + (settings.update ? `<br><b class="newer">⬆ 有新版本 ${esc(settings.update)}：打開桌面的「神廟浮窗」按更新</b>` : '')

const text = (html) => {
  const el = document.createElement('div')
  el.innerHTML = html.replace(/<br>|<small>/g, ' $&')
  return inGameText(el.textContent.trim().replace(/\s+/g, ' '))
}

function boardLayer(scale, state, runs, optional = []) {
  const { x, y, dx, dy } = reading.geometry
  const size = dx * scale * Math.SQRT2
  const moves = plan?.moves ?? []
  const board = plan?.board ?? state.board
  const route = plan?.route?.tiles ?? []
  const cells = Array.from({ length: 81 }, (_, i) => {
    const order = moves.findIndex((m) => m.i === i)
    const run = runs.findIndex((r) => r.i === i)
    const now = board[i]
    const before = state.board[i]
    const raised = order < 0 && now && before && now.id === before.id && now.t > before.t
    const changed = order < 0 && now && before && now.id !== before.id && now.id !== 'path'
    const cls = ['cell']
    let html = ''
    if (order >= 0) {
      cls.push('filled', 'proposed', now?.id === 'path' ? 'road' : 'room')
      html = tileArt(board, i).replace(/<i class="link[^>]*><\/i>/g, '') + `<b>${order + 1}</b>`
    } else if (raised || changed) html = `<small class="up">↑${roman[now.t]}</small>`
    if (plan?.sacrifice?.i === i) cls.push('cut')
    if (plan?.spend.some((s) => s.i === i && state.inventory[s.n] === 'lock')) {
      cls.push('clear')
      html += '<i class="run">保護</i>'
    }
    if (optional.includes(i) && order < 0) {
      cls.push('clear')
      html += '<i class="run">可選</i>'
    }
    if (route.includes(i)) cls.push('onRoute')
    if (run >= 0) {
      cls.push('clear')
      html += `<i class="run">清${run + 1}</i>`
    }
    return `<div class="${cls.join(' ')}">${html}</div>`
  })
  return `<div class="board ovBoard" style="width:${size * 13.5}px">
    <div class="grid" style="width:${size * 9}px;left:${x * scale}px;top:${(y + 8 * dy) * scale}px;
      transform:translate(-50%,-50%) scaleY(${dy / dx}) rotate(45deg);--upright:rotate(-45deg) scaleY(${dx / dy})">${cells.join('')}</div></div>`
}

function runList(list, board) {
  return list
    .map(({ i }, n) => {
      const fresh = plan?.moves.some((m) => m.i === i)
      return `<span class="chip${fresh ? ' new' : ''}"><b>清${n + 1}</b>${glyph(board[i].id)}${esc(inGameName(board[i]))}</span>`
    })
    .join('')
}

// 手上的每個聖徽：這趟該用，還是留到什麼時候
function medalList(state, solved, inside = false) {
  const { inventory } = state
  if (!inventory.length) return ''
  const now = new Map()
  if (!inside && solved) {
    for (const { n, i } of solved.spend) {
      const room = inGameName(solved.board[i])
      if (inventory[n] === 'upgrade') now.set(n, `用在「${room}」，升到 ${roman[solved.board[i].t]}（盤面上標 ↑）。`)
      else if (inventory[n] === 'lock') now.set(n, `用在「${room}」（盤面上標「保護」），擋下一次拆除。`)
      else now.set(n, `放在盤面上「${room}」的號碼那格。`)
    }
    if (solved.reroll) now.set(inventory.indexOf('reroll'), solved.moves.length ? '先放完有號碼的卡，再用它重抽剩下的卡，然後再按一次熱鍵。' : '現在就用，重抽全部手牌，然後再按一次熱鍵。')
    for (const { item, i } of roomMedallions(state, solved))
      now.set(inventory.indexOf(item), item === 'extra' ? '這趟會打建築師，運行神廟前用在建築師之室，多一格獎勵。' : `用在「${inGameName(solved.board[i])}」，重骰成別的獎勵。`)
    let left = medallionUse(state, solved).waystone.use
    inventory.forEach((item, n) => item === 'waystone' && left-- > 0 && now.set(n, '運行神廟前用掉，加一條詞綴。'))
  }
  const spare = solved ? spareMedallion(state, solved.moves.length || solved.spend.length ? solved : undefined) : null
  const rows = inventory.map((item, n) => {
    const note = now.get(n) ?? (spare?.n === n ? '滿 6 個就撿不到新的，要丟先丟這個。' : medalWait(item, settings.strategy))
    return `<div class="move"><b class="${now.has(n) ? '' : 'off'}">${now.has(n) ? '用' : '留'}</b>${medal(item)}<span>${esc(medalName(item))}<small>${esc(note)}</small></span></div>`
  })
  return `<h3>聖徽</h3>${rows.join('')}`
}

function panelBody(state, visit) {
  const board = plan?.board ?? state.board
  const row = (n, card, label, note) =>
    `<div class="move"><b>${n}</b>${glyph(card.id, card.mask)}<span>${esc(label)}${note ? '<small>' + esc(note) + '</small>' : ''}</span></div>`
  const out = []
  if (plan?.moves.length) {
    out.push('<h3>依照號碼放卡，先放 1</h3>')
    plan.moves.forEach((m, n) => {
      const card = plan.cards[m.index]
      const result = plan.board[m.i]
      const grows = result && result.id !== 'path' && (result.id !== card.id || result.t > card.t)
      const notes = [
        m.side ? '放外圍，拆除時先擋刀' : '',
        m.spare ? '放來獻祭用' : '',
        grows ? '放好後變成 ' + inGameName(result) + ' ' + roman[result.t] : '',
      ].filter(Boolean)
      out.push(row(n + 1, card, inGameName(card), notes.join('・')))
    })
  }
  const skipped = (plan?.skipped ?? []).map((i) => state.hand[i]).filter(Boolean)
  if (skipped.length) out.push(`<p>不用放：${esc(skipped.map(inGameName).join('、'))}</p>`)
  // 獻祭和跳過這輪：直接用解算器自己的文字（聖徽另外寫）
  for (const el of document.querySelectorAll('.controls .actions .use, .controls .actions .skip')) {
    if (el.querySelector('[src*="Medallion"]')) continue
    const art = el.querySelector('.glyph')?.outerHTML ?? ''
    const label = text(el.innerHTML).replace(/\s*[A-I][1-9]\b/g, '')
    if (label) out.push(`<div class="use move"><b class="off">+</b>${art}<span>${esc(label)}</span></div>`)
  }
  out.push(medalList(state, plan))
  if (visit?.rooms.length) {
    const goal = visit.boss === 'atziri' ? '進場後先清這些，阿茲里的門才會開' : visit.boss === 'architect' ? '進場後先清這些，建築師的門才會開' : '進場後值得清的房間'
    out.push(`<h3>${goal}</h3><div class="runs">${runList(visit.rooms, board)}</div>`)
  }
  const status = settings.strategy === 'rush' ? rushStatus(board) : text(document.querySelector('.controls .rushNote')?.innerHTML ?? '').replace(/\s*[A-I][1-9]\b/g, '')
  if (/[\u4e00-\u9fff]/.test(status)) out.push(`<p class="status">${esc(status)}</p>`)
  const door = doubtfulDoor(board)
  if (door) out.push(`<p class="alert">⚠ ${esc(door)}</p>`)
  return out.join('')
}

// 速通路線目前走到哪一步（條件跟解算器的 rushNote 一樣，文字改用遊戲用語）
function rushStatus(board) {
  if (royalAtRisk(board)) return '先不要運行神廟：阿茲里的門還沒接上，皇家通道室可能會先被拆掉。'
  const route = bossRoute(board)
  if (route.stage === 'missing' || !route.tiles.length) return '找不到通往頭目的路，先對一下盤面有沒有讀錯。'
  const need = route.ready ? doorsNeed(board) : 0
  if (route.stage === 'architect') {
    if (need) return `建築師的門這趟打不開，還差 ${need} 間房。`
    if (route.ready) return '這趟可以打建築師。打完在他的控制台選「皇家通道室」（區域等級要 75 以上才會有）。'
    if (route.detour) return '現在沒有一張卡能直接補上缺口，要繞路接建築師。'
    return `還沒接到建築師，差 ${route.gaps.length} 格。`
  }
  if (need) return `運行前再接 ${need} 間房，不然皇家通道室打不開，還可能消失。`
  if (route.ready) return '這趟可以打阿茲里：先完成皇家通道室的儀式，再進去打她。'
  if (reachable(board).has(atziriDoor)) return '阿茲里門口已經接好，下一步是接上皇家通道室。'
  return '先把路接到阿茲里門口，再接皇家通道室；太早接，它可能一趟就消失。'
}

// 房間能不能直接接頭目房，還沒在遊戲裡驗證過，遇到就提醒
function doubtfulDoor(board) {
  const n = plan?.moves.findIndex((m) => {
    const card = board[m.i]
    return card && card.id !== 'path' && plan.route?.tiles.includes(m.i) && linked(board, m.i).some((j) => ['architect', 'access'].includes(board[j]?.id))
  })
  if (n === undefined || n < 0) return ''
  return `第 ${n + 1} 張是用房間直接接頭目房，這點還沒在遊戲裡驗證。放了之後如果沒接上，改放路徑卡。`
}

const around = (i) => [i - 9, i + 9, ...(i % 9 ? [i - 1] : []), ...(i % 9 < 8 ? [i + 1] : [])]
// 沒看到、而且緊貼著已放房間的格子：很可能有東西，漏掉會讓建議整個錯掉
function blockedTiles() {
  const board = reading.board
  return Array.from({ length: 81 }, (_, i) => i).filter((i) => !Object.hasOwn(board, i) && around(i).some((j) => board[j]))
}

function warnings() {
  const out = []
  if (reading.doubtful.length) out.push(`有 ${reading.doubtful.length} 格看不太清楚，放之前先對一下。`)
  if (reading.unread) out.push(`有 ${reading.unread} 張手牌認不出來，沒有算進去。`)
  if (reading.hand?.partial) out.push('手牌清單沒有完整入鏡。')
  return out
}

// ---- 卡放完了（或已經進神殿）：畫怎麼走 ----
const entrance = 76
const bossRooms = ['architect', 'access']

// 兩格之間最短的路，沿著有開門的格子走。中途不穿過頭目房，也盡量不穿過沒列在清單的房間（要多打一場）
function wayTo(board, from, to, stops) {
  const back = new Map([[from, -1]])
  const cost = new Map([[from, 0]])
  const queue = [from]
  for (const i of queue) {
    if (i === to || (i !== from && bossRooms.includes(board[i].id))) continue
    for (const j of linked(board, i)) {
      const next = cost.get(i) + (board[j].id === 'path' || stops.includes(j) ? 1 : 4)
      if (next >= (cost.get(j) ?? Infinity)) continue
      cost.set(j, next)
      back.set(j, i)
      queue.push(j)
    }
  }
  if (!back.has(to)) return null
  const way = []
  for (let i = to; i >= 0; i = back.get(i)) way.unshift(i)
  return { way, cost: cost.get(to) }
}

// 在入口時照解算器排的順序；已經走到別處時，從最近的開始。頭目永遠最後
function walk(board, from, rooms, bosses) {
  const legs = []
  const go = (to) => {
    const next = wayTo(board, from, to, rooms)
    if (!next) return
    legs.push(next.way)
    from = to
  }
  const left = rooms.filter((i) => i !== from)
  const inOrder = from === entrance
  while (left.length) {
    const near = (i) => wayTo(board, from, i, rooms)?.cost ?? Infinity
    if (!inOrder) left.sort((a, b) => near(a) - near(b))
    go(left.shift())
  }
  bosses.filter((i) => i !== from).forEach(go)
  return legs
}

function routeLayer(scale, legs, must) {
  const { x, y, dx, dy } = reading.geometry
  const at = (i) => [(x + ((i % 9) - Math.floor(i / 9)) * dx) * scale, (y + ((i % 9) + Math.floor(i / 9)) * dy) * scale]
  const color = must ? '#ffd47d' : '#97d0ff'
  const unit = dx * scale
  const lines = legs.map((way, n) => {
    const points = way.map(at)
    if (!n && way[0] === entrance && player !== entrance) points.unshift([(x - 5 * dx) * scale, (y + 13 * dy) * scale]) // 入口的圓圈
    return `<polyline points="${points.map((p) => p.join()).join(' ')}"/>`
  })
  const marks = legs.map((way, n) => {
    const [cx, cy] = at(way.at(-1))
    return `<circle cx="${cx}" cy="${cy - unit * 0.42}" r="${unit * 0.27}"/><text x="${cx}" y="${cy - unit * 0.42}" font-size="${unit * 0.36}">${n + 1}</text>`
  })
  return `<svg class="ovRoute" style="--line:${color};--thick:${unit * 0.1}px">${lines.join('')}${marks.join('')}</svg>`
}

// 打過的房間，圖示會變成全灰（12/31 用玩家進場前後的截圖比對）。跟原本的圖示比顏色濃度
const vivid = ({ pixels, w, h }, cx, cy, r) => {
  let sum = 0
  let count = 0
  for (let y = Math.round(cy - r); y <= cy + r; y++)
    for (let x = Math.round(cx - r); x <= cx + r; x++) {
      if (x < 0 || y < 0 || x >= w || y >= h) continue
      const [red, green, blue] = pixels.subarray(4 * (y * w + x))
      const most = Math.max(red, green, blue)
      if (most <= 55) continue
      sum += (most - Math.min(red, green, blue)) / most
      count++
    }
  return count > 15 ? sum / count : null
}
async function clearedRooms(board) {
  const done = new Set()
  if (player === null) return done
  await Promise.all([...reachable(board)].map(async (i) => {
    const { id } = board[i]
    if (id === 'path' || bossRooms.includes(id) || i === player) return
    const holder = document.createElement('div')
    holder.innerHTML = glyph(id)
    const icon = holder.querySelector('img')
    await icon.decode()
    const canvas = new OffscreenCanvas(48, 48).getContext('2d', { willReadFrequently: true })
    canvas.fillStyle = '#0f0c0a'
    canvas.fillRect(0, 0, 48, 48)
    canvas.drawImage(icon, 0, 0, 48, 48)
    const usual = vivid({ pixels: canvas.getImageData(0, 0, 48, 48).data, w: 48, h: 48 }, 24, 24, 17)
    const now = vivid(picture, ...centerOf(reading.geometry, i), reading.geometry.dx * 0.33)
    if (usual !== null && now !== null && now < usual * 0.6) done.add(i)
  }))
  return done
}

async function drawRoute(state) {
  const board = state.board
  const inside = player !== null // 進了神殿，盤面上才有綠色小人
  const empty = { board, moves: [], cards: [], skipped: [], spend: [], reroll: false }
  if (!inside && state.inventory.length) plan = calculatePlan({ ...state, hand: [] }) // 卡放完了，還可以用聖徽
  const solved = inside ? empty : (plan ?? empty)
  const visit = roomsToRun(state, solved, board)
  const boss = visit?.boss ?? null
  const done = await clearedRooms(board)
  const from = player === null || player === gate ? entrance : player
  let must = visit?.rooms.map((r) => r.i) ?? []
  if (boss && done.size) {
    // 開門只看清了幾間：已經清過的先扣掉，再補最近的
    const road = bossRoute(board).tiles
    const keep = must.filter((i) => !done.has(i) && (road.includes(i) || !visit.rooms.find((r) => r.i === i).small))
    const near = (i) => wayTo(board, from, i, must)?.cost ?? Infinity
    const more = must.filter((i) => !done.has(i) && !keep.includes(i)).sort((a, b) => near(a) - near(b))
    must = [...keep, ...more.slice(0, Math.max(0, doorRooms(board) - done.size - keep.length))]
  } else must = must.filter((i) => !done.has(i))
  const bosses = boss ? [board.findIndex((c) => c?.id === (boss === 'atziri' ? 'access' : 'architect'))] : []
  if (boss === 'atziri') bosses.push(atziriDoor)
  const arrived = bosses.indexOf(from) // 人已經在頭目房：前面的都不用再走
  if (arrived >= 0) {
    must = []
    bosses.splice(0, arrived + 1)
  }
  // 沒有一定要打的房間：另外找值得順路打的（頭目可能掉聖徽）
  const need = must.length + bosses.length > 0 || arrived >= 0
  const spare = need ? [] : (roomsToRun({ ...state, rush: false }, solved, board)?.rooms.map((r) => r.i).filter((i) => !done.has(i)) ?? [])
  const legs = walk(board, from, need ? must : spare, bosses)
  const stops = legs.map((way) => way.at(-1))
  const label = (i) => (i === atziriDoor && boss === 'atziri' ? '阿茲里' : inGameName(board[i]))
  const list = stops.map((i, n) => `<div class="move"><b${need ? '' : ' class="blue"'}>${n + 1}</b>${board[i] ? glyph(board[i].id) : ''}<span>${esc(label(i))}</span></div>`).join('')
  const out = []
  if (from !== entrance || done.size) out.push(`<p>從你現在的位置開始${done.size ? `，已經清過的 ${done.size} 間（灰色圖示）不列` : ''}。</p>`)
  if (need) {
    if (arrived >= 0) out.push(`<p class="status">你已經在「${esc(inGameName(board[from]))}」。</p>`)
    if (list) out.push(`<h3>${boss ? '沿著金線走，最後打頭目' : '沿著金線走'}</h3>${list}`)
    if (boss && must.length) out.push('<p>沿路先清房間，頭目的門才會開。</p>')
    if (boss === 'architect') out.push(`<p class="status">打完建築師，打開他的控制台再按一次 ${esc(settings.hotkey)}，會告訴你獎勵放哪。</p>`)
    else if (boss === 'atziri') out.push('<p class="status">先完成皇家通道室的儀式，再進去打阿茲里。建築師這趟別打。</p>')
    else out.push('<p>打完就可以離開，關閉神廟拿下一輪的卡。</p>')
  } else {
    out.push('<p class="status">這趟沒有一定要打的房間，也打不到頭目。可以直接離開，關閉神廟拿下一輪的卡。</p>')
    if (list) out.push(`<h3>想多打聖徽，再沿藍線走</h3>${list}<p>這幾間的頭目有機會掉聖徽，不打也沒關係。</p>`)
  }
  out.push(medalList(state, solved, inside))
  const alerts = warnings().map((l) => l.replace('放之前', '走之前'))
  const { right, top, width, height } = settings.panel
  const size = innerHeight / 1080
  overlay.innerHTML =
    (solved.spend.length ? boardLayer(innerWidth / reading.width, state, []) : '') +
    routeLayer(innerWidth / reading.width, legs, need) +
    `<section class="ovPanel controls" style="right:${right * size}px;top:${top * size}px;width:${width}px">
      <div class="ovHead"><img src="./logo.svg" alt=""><h2>這趟怎麼走</h2><span>${strategyNames[settings.strategy] ?? ''}</span></div>
      <div class="ovBody">${alerts.map((l) => '<p class="alert">⚠ ' + esc(l) + '</p>').join('')}${out.join('')}</div>
      <div class="ovFoot">${foot.replace('放完一張按', '盤面有變時按')}</div>
    </section>`
  const panel = overlay.querySelector('.ovPanel')
  panel.style.transform = `scale(${Math.min(1, height / panel.offsetHeight) * size})`
  overlay.classList.add('ready')
  return {
    ok: true,
    reason: 'route',
    moves: [],
    must: [...must, ...bosses],
    player,
    cleared: [...done].sort((a, b) => a - b),
    inventory: state.inventory,
    spend: solved.spend.map(({ n, i }) => [state.inventory[n], i]),
    stops,
    legs,
    boss,
    hand: [],
    warnings: alerts,
    board: Object.fromEntries(board.flatMap((c, i) => (c ? [[i, c.id + (c.id === 'path' ? c.mask : c.t)]] : []))),
    geometry: reading.geometry,
    art: { ...Object.fromEntries(board.flatMap((c, i) => (artwork[c?.id] ? [[i, artwork[c.id]]] : []))), [atziriDoor]: 'IconAtziri' }, // 小地圖用
  }
}

function draw() {
  const state = saved()
  if (!state.hand.length && !reading.unread && !plan?.moves.length) return drawRoute(state)
  const scale = innerWidth / reading.width
  const board = plan?.board ?? state.board
  const visit = plan && !plan.reroll ? roomsToRun(state, plan) : null // 要重抽就還沒定案
  const runs = visit?.rooms ?? []
  const alerts = warnings()
  const body = panelBody(state, visit)
  const size = innerHeight / 1080 // 設定值以 1080p 為準
  const { width, height } = settings.panel
  const [right, top] = [settings.panel.right * size, settings.panel.top * size]
  overlay.innerHTML =
    boardLayer(scale, state, runs) +
    `<section class="ovPanel controls" style="right:${right}px;top:${top}px;width:${width}px">
      <div class="ovHead"><img src="./logo.svg" alt=""><h2>神廟解算器</h2><span>${strategyNames[settings.strategy] ?? ''}</span></div>
      <div class="ovBody">${alerts.map((l) => '<p class="alert">⚠ ' + esc(l) + '</p>').join('')}${body || '<p>這個盤面沒有需要放的卡。</p>'}</div>
      <div class="ovFoot">${foot}</div>
    </section>`
  const panel = overlay.querySelector('.ovPanel')
  const fit = Math.min(1, height / panel.offsetHeight) * size
  panel.style.transform = `scale(${fit})`
  overlay.classList.add('ready')
  return {
    ok: true,
    moves: (plan?.moves ?? []).map((m, n) => ({ n: n + 1, i: m.i, card: plan.cards[m.index].id, mask: plan.cards[m.index].mask })),
    runs: runs.map((r) => r.i),
    route: plan?.route?.tiles ?? [],
    boss: visit?.boss ?? null,
    reroll: !!plan?.reroll,
    warnings: alerts,
    hand: state.hand.map((c) => c.id),
    inventory: state.inventory,
    board: Object.fromEntries(state.board.flatMap((c, i) => (c ? [[i, c.id + (c.id === 'path' ? c.mask : c.t)]] : []))),
    geometry: reading.geometry,
    fit,
  }
}

// ---- 建築師的控制台（打完建築師放獎勵房） ----
// 每個亮格各試一次皇家通道室：先看會不會提早接通而被拆，再看離女王門口還差幾格
function fallbackRoyal(state, index) {
  const spots = state.encounter.tiles.map((i) => {
    const board = state.board.slice()
    board[i] = tile('access')
    const route = bossRoute(board)
    return { i, gaps: route.tiles.length ? route.gaps.length + Number(route.detour) : 99 }
  })
  const best = spots.sort((a, b) => a.gaps - b.gaps)[0]
  return best && { index, i: best.i, card: tile('access') }
}

async function uniqueOnCard() {
  try {
    return (await (await fetch('./unique')).json()).name
  } catch {
    return '' // 讀不到就不顯示，不影響放卡建議
  }
}

async function consoleRewards(blocked) {
  const unique = reading.rewards.items.some((c) => c.id === 'uniques') ? await uniqueOnCard() : ''
  // 說明框蓋住的格子先當成路：算獎勵房只看亮格，但路要連得回入口才算得出來
  if (blocked.length) for (let i = 0; i < 81; i++) if (!Object.hasOwn(reading.board, i)) reading.board[i] = { id: 'path', mask: 15 }
  // 速通模式下，盤面上已經有皇家通道室時，解算器會當成控制台用過了；其實還可以放第二張
  const state = { ...applyCapture({ ...start, rush: false }, { board: reading.board, rewards: reading.rewards, lit: reading.lit ?? [] }), rush: start.rush }
  const event = state.encounter
  if (!event?.cards.length)
    return fail('讀不到建築師的獎勵', ['確認整個盤面和左邊的卡都看得到，而且建築師有接到入口，再按一次。'], 'console-unread')
  const royal = event.cards.findIndex((c) => c.id === 'access')
  const placed = state.board.some((c) => c?.id === 'access')
  const chosen = event.tiles.length > 0
  // 沒選卡就沒有亮格：拿所有空格來算，只告訴玩家最想要的那一格
  if (!chosen) event.tiles = state.board.flatMap((_, i) => (canMark(state.board, i) ? [i] : []))
  const result = planEncounter(state)
  let moves = result.moves
  let risky = false
  if (chosen && royal >= 0 && state.rush && !moves.some((m) => m.index === royal)) {
    const spare = fallbackRoyal(state, royal)
    if (spare) {
      moves = [spare]
      risky = true
    }
  }
  if (!chosen) moves = moves.filter((m) => m.index === royal)
  const optional = chosen && !risky ? result.optional.filter((m) => !m.replaces) : []
  const board = state.board.slice()
  for (const m of moves) board[m.i] = m.card
  plan = { moves, board, cards: event.cards.map((c) => tile(c.id)), route: { tiles: [] }, spend: [] }

  const out = unique ? [`<p class="status">你點的這張密庫是：<b>${esc(unique)}</b></p>`] : []
  if (!chosen && placed) {
    out.push('<p class="status">皇家通道室已經放好了。</p>')
    out.push(`<p>還想放第二張，就點左邊一張獎勵卡再按一次 ${esc(settings.hotkey)}。點了也沒有格子亮，就是放完了，可以離開神殿。</p>`)
  } else if (!chosen) {
    out.push(`<p class="status">${royal < 0 ? `先點左邊一張獎勵卡，讓可以放的格子亮起來，再按一次 ${esc(settings.hotkey)}。` : `先點「皇家通道室」讓格子亮起來，再按一次 ${esc(settings.hotkey)}。`}</p>`)
    if (moves.length) out.push('<p>金色那格最理想。有亮就直接放；沒亮就等再按一次的建議。</p>')
  } else {
    if (moves.length) out.push('<h3>依照號碼放</h3>')
    moves.forEach((m, n) => out.push(`<div class="move"><b>${n + 1}</b>${glyph(m.card.id)}<span>${esc(inGameName(m.card))}</span></div>`))
    if (optional.length) {
      out.push('<h3>還有亮格時可以放（藍框）</h3>')
      for (const m of optional)
        out.push(`<div class="move"><b class="off">+</b>${glyph(m.card.id)}<span>${esc(inGameName(m.card))}${m.card.id === 'uniques' ? `<small>點這張卡再按 ${esc(settings.hotkey)}，會顯示是哪件傳奇</small>` : ''}</span></div>`)
    }
    if (!moves.length && !optional.length) out.push('<p>這次的亮格沒有建議放的位置。</p>')
    if (risky) out.push('<p class="alert">⚠ 亮的格子都會太早接通皇家通道室。下一趟先把路接到阿茲里門口，再運行神廟。</p>')
    else if (moves.some((m) => m.index === royal)) {
      const gaps = bossRoute(board).gaps.length
      out.push(`<p class="status">${gaps ? `放好後，離可以打阿茲里還差 ${gaps} 格，下一趟補。` : '放好後，通道室和阿茲里門口就都接上了（拆除前）。'}</p>`)
    }
  }
  if (royal >= 0 || placed) out.push('<p>放了就拿不回來。這趟別接著打阿茲里，兩個頭目同一趟打會多拆房間。</p>')

  const alerts = blocked.length ? [`說明框擋住了 ${blocked.length} 格，那幾格先當成路來算，不影響亮格。`] : warnings()
  const scale = innerWidth / reading.width
  const size = innerHeight / 1080
  const { right, top, width, height } = settings.panel
  overlay.innerHTML =
    boardLayer(scale, state, [], optional.map((m) => m.i)) +
    `<section class="ovPanel controls" style="right:${right * size}px;top:${top * size}px;width:${width}px">
      <div class="ovHead"><img src="./logo.svg" alt=""><h2>建築師的獎勵</h2><span>${strategyNames[settings.strategy] ?? ''}</span></div>
      <div class="ovBody">${alerts.map((l) => '<p class="alert">⚠ ' + esc(l) + '</p>').join('')}${out.join('')}</div>
      <div class="ovFoot">${foot}</div>
    </section>`
  const panel = overlay.querySelector('.ovPanel')
  panel.style.transform = `scale(${Math.min(1, height / panel.offsetHeight) * size})`
  overlay.classList.add('ready')
  return {
    ok: true,
    reason: chosen ? 'console' : 'console-pick-card',
    moves: moves.map((m, n) => ({ n: n + 1, i: m.i, card: m.card.id })),
    optional: optional.map((m) => ({ i: m.i, card: m.card.id })),
    risky,
    unique,
    lit: chosen ? event.tiles : [],
    hand: event.cards.map((c) => c.id),
    boss: null,
    warnings: alerts,
    board: Object.fromEntries(state.board.flatMap((c, i) => (c ? [[i, c.id + (c.id === 'path' ? c.mask : c.t)]] : []))),
    geometry: reading.geometry,
  }
}

async function scan() {
  const response = await fetch('./shot')
  const file = new File([await response.blob()], 'shot.png', { type: 'image/png' })
  const bitmap = await createImageBitmap(file)
  const canvas = new OffscreenCanvas(bitmap.width, bitmap.height).getContext('2d', { willReadFrequently: true })
  canvas.drawImage(bitmap, 0, 0)
  picture = imageData(canvas.getImageData(0, 0, bitmap.width, bitmap.height))
  const carrier = new DataTransfer()
  carrier.items.add(file)
  document.body.dispatchEvent(new ClipboardEvent('paste', { clipboardData: carrier, bubbles: true }))
  await until(() => reading || failure, 12000)
  if (failure || !reading) return fail('讀不到畫面', ['截圖沒有讀成功，再按一次看看。'], failure ?? 'timeout')
  if (!reading.board) return fail('找不到神廟盤面', ['先打開神廟主控台，讓整個盤面（包含入口或阿茲里）都看得到，再按一次。'], 'no-board')
  const blocked = blockedTiles()
  if (reading.rewards) return consoleRewards(blocked)
  if (blocked.length) return fail('盤面被擋住了', [`有 ${blocked.length} 格靠近房間的位置看不到。滑鼠移到空白處，讓提示框消失，再按一次 ${settings.hotkey}。`], 'covered')
  const apply = await until(() => modal.open && modal.querySelector('[data-shot="apply"]'), 3000)
  if (!apply) return fail('盤面沒有讀完整', ['把滑鼠移到空白處再按一次。'], 'no-apply')
  if (apply.disabled) return fail('盤面沒有讀完整', ['滑鼠移到空白處，確認盤面沒有被擋住，再按一次。'], 'apply-disabled')
  apply.click()
  if (saved().phase === 'plan') {
    const solve = await until(() => document.querySelector('.controls [data-act="solve"]:enabled'), 400)
    solve?.click()
  }
  if (saved().phase === 'review') await until(() => plan && document.querySelector('.controls .actions'), 25000)
  await wait(30) // 等翻譯層處理完
  if (saved().phase === 'setup') return fail('看不到頭目房', ['盤面上找不到建築師之室或入口的路，確認整個盤面都看得到。'], 'setup')
  return draw()
}

function fail(title, lines, reason) {
  toast(title, lines)
  return { ok: false, reason, title }
}

window.scanResult = scan().catch((error) => fail('浮窗出錯了', ['再按一次看看。'], String(error?.stack ?? error)))
