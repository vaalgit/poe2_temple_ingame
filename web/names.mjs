// 解算器的譯名跟遊戲不同，這裡換成遊戲裡看得到的房名（每一階名字不一樣）。
// 來源：玩家的遊戲截圖與 PoE2DB 繁中。
import { rooms } from './rooms.mjs'

const tiers = {
  garrison: ['衛兵所', '軍隊憩所', '戰爭聖殿'],
  commander: ['指揮官之室', '中樞指揮所', '軍團本部'],
  armoury: ['倉庫', '軍械室', '畫廊'],
  legion: ['毒蛇營房', '毒蛇營房', '菁英軍團'],
  transcendent: ['鋼筋血肉居所', '鋼筋血肉居所', '集群軍團'],
  smithy: ['青銅工坊', '鋼鍛之室', '黃金熔爐'],
  golem: ['工坊', '自運研究所', '石衛軍團'],
  generator: ['發電機房', '恩賜神殿', '日耀匯流之間'],
  spymaster: ['情報師書房', '陰影之殿', '無所不在全視監'],
  thaumaturge: ['奇術師實驗室', '奇術師切割所', '奇術師大教堂'],
  alchemy: ['靈魂密室', '核心機匠所', '宏大魂器庫'],
  corruption: ['緋紅大廳', '腐敗孳生室', '腐敗之地'],
  sacrifice: ['獻祭祭壇', '獻祭殿堂', '奉獻之峰'],
  synth: ['義肢研究室', '合膚聖所', '超越熔鑄爐'],
  surgeon: ['手術病房', '手術劇院', '手術交響殿'],
  vault: ['密封密庫'],
  access: ['皇家通道室'],
  architect: ['建築師之室'],
  gems: ['敬畏寶庫'],
  uniques: ['遠古聖物密庫'],
  tablets: ['碑牌研究密庫'],
  extraction: ['萃取室'],
  path: ['路徑'],
}
export function inGameName({ id, t = 1 }) {
  const names = tiers[id]
  if (names) return names[Math.min(t, names.length) - 1]
  return inGameText(rooms[id]?.name ?? id)
}

// 解算器文字（已翻成中文的句子）裡的房名 → 遊戲房名
const words = [
  ['駐軍房', '衛兵所'], ['指揮官房', '指揮官之室'], ['軍械庫', '倉庫'], ['鍛造廠', '青銅工坊'],
  ['間諜首領', '情報師書房'], ['軍團兵營', '毒蛇營房'], ['合成血肉實驗室', '義肢研究室'],
  ['血肉外科醫師', '手術病房'], ['超凡兵營', '鋼筋血肉居所'], ['魔像工坊', '工坊'], ['鍊金實驗室', '靈魂密室'],
  ['奇術師', '奇術師實驗室'], ['腐化密室', '緋紅大廳'], ['獻祭密室', '獻祭祭壇'], ['寶藏密庫', '密封密庫'],
  ['皇家通道', '皇家通道室'], ['道路', '路徑'], ['探索神廟', '運行神廟'],
]
export function inGameText(line) {
  let out = line
  words.forEach(([from], n) => (out = out.replaceAll(from, `\u0001${n}\u0002`)))
  return out.replace(/\u0001(\d+)\u0002(室)?/g, (_, n, extra) => {
    const name = words[n][1]
    return name + (extra && !name.endsWith('室') ? extra : '')
  })
}

// 聖徽：名稱來自 PoE2DB 繁中；使用時機照解算器的規則整理
const medals = {
  reroll: ['普希瓦爾聖徽', '手上的卡接不上想要的位置時再用，會重抽所有還沒放的卡。'],
  upgrade: ['克特帕托聖徽', '讓一間房升一階。'],
  lock: ['瓦爾羅特聖徽', '有不能被拆的房間或路時，運行神廟前用，擋下一次。'],
  add: ['烏爾摩堤聖徽', '等盤面有適合它的位置時，當一張卡放。'],
  extra: ['艾斯祖太聖徽', '要打建築師那趟，運行神廟前用在建築師之室，多一格獎勵。'],
  reward: ['荷霖蔡聖徽', '盤面上有不想要的獎勵房時，運行神廟前用來重骰。'],
  waystone: ['善堤比聖徽', '運行神廟前用，隨機加一條換界石詞綴。怪會變強，獎勵也變多。'],
}
const rushWait = {
  upgrade: '速通用不到。留到蓋黃金熔爐時，把熔爐從 III 升到 IV（要先點升 IV 階的天賦）。',
  reroll: '手上的卡接不到頭目時再用，會重抽所有還沒放的卡。',
  lock: '路的末端快被拆時，運行神廟前用，保住一趟。',
}
export function medalName(item) {
  const [kind, id] = item.split(':')
  return medals[kind][0] + (id ? `（${inGameName({ id })}）` : '')
}
export function medalWait(item, strategy) {
  const kind = item.split(':')[0]
  if (strategy === 'rush' && rushWait[kind]) return rushWait[kind]
  if (kind === 'upgrade') return strategy === 'smithies' ? '等青銅工坊到 II 階以上再用在它身上。' : '等有值得升的房間再用，每間房只能用一次。'
  return medals[kind][1]
}
