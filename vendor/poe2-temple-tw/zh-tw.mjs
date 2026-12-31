// Traditional Chinese (Taiwan) UI localization layer for Temple Solver.

// 1. 跨 HTML 標籤的結構化段落替換（解決 <strong>, <a>, <input> 切斷純文字節點的問題）
const htmlRules = [
  [
    /Stacking more than three of the same room now gives weaker bonuses, so <strong>we revised our strategy based on the Snake framework<\/strong>\. In our simulations, the new version is only 16% less efficient than the old one was before the nerf, and Temple is still a strong farm\./g,
    '堆疊超過三個相同房間現在獲得的加成會變弱，因此<strong>我們基於「蛇形架構」修訂了策略</strong>。在模擬測試中，新版本的效率僅比削弱前低 16%，神廟依然是非常強力的刷圖玩法。'
  ],
  [
    /Patch notes &amp; discussion|Patch notes & discussion/g,
    '更新日誌與討論'
  ],
  [
    /<strong>Snake is on by default\.<\/strong> Get all 36 Temple Atlas points before you build the full chain\. You can turn it off in (<button[^>]*>)Settings(<\/button>)\./g,
    '<strong>蛇形策略預設為開啟。</strong>在建造完整長鏈之前，請先取得全部 36 點神廟輿圖天賦。你可以隨時在 $1設定$2 中關閉它。'
  ],
  [
    /Aim for <strong>all 36 Temple Atlas points<\/strong> as you build\. Take reduced destabilisation first to keep more rooms\./g,
    '建造神廟的同時，請以取得<strong>全部 36 點神廟輿圖天賦</strong>為目標。優先點出「降低不穩定化」以保留更多房間。'
  ],
  [
    /<strong>Skip this hand<\/strong><br>Hold Ctrl and click Run Temple in game\. On controller, accept the prompt\./g,
    '<strong>跳過這手牌</strong><br>在遊戲中按住 Ctrl 並點擊「探索神廟」。若使用手把，請直接確認跳過提示。'
  ],
  [
    /<strong>Nothing worth running<\/strong><br>Go in, leave and close the temple\. Your next cards come either way\./g,
    '<strong>沒有值得探索的房間</strong><br>進入神廟後直接離開並關閉神廟即可。無論如何你都會獲得下一輪卡牌。'
  ],
  [
    /<strong>Pick 3 for currency\.<\/strong> Pick 2 if you need medallions while building\. This choice affects Atziri’s Vault only\./g,
    '<strong>追求通貨請選 3。</strong>若建造期間缺勳章可選 2。此選項僅影響阿茲里密庫的獎勵。'
  ],
  [
    /From the start go up left, up, up right, up, right and up to Atziri’s Assets\. Select option (\d+), ([^.]+)\./g,
    '從起點依序往左上、上、右上、上、右、上點出「阿茲里的資產」。選擇第 $1 項：$2。'
  ],
  [
    /Select <strong>Build a Layout<\/strong> at the top\. Pick a room and tap a green tile\. Only legal tiles light up\. Copy the code to keep it or share it\./g,
    '點擊頂部的<strong>建立配置</strong>。選擇房間並點擊綠色格子（只有合法位置會亮起）。複製代碼即可保存或分享。'
  ],
  [
    /Choose <strong>Custom<\/strong> and paste the code\. Your layout shows faintly on the board\. The solver places the rooms it needs, uses spare Paths to reach the next ones and adds spare rooms around it to absorb losses\./g,
    '選擇<strong>自訂</strong>並貼上代碼，你的目標配置會以半透明顯示在版面上。解算器會自動放置所需房間、用多餘道路連接，並在周圍放置備用房間吸收損失。'
  ],
  [
    /<strong>Keep Royal Access disconnected until you can also reach E1\.<\/strong> Opening early risks losing the chamber\./g,
    '<strong>在能同時抵達 E1 之前，請勿連接王室通道密室。</strong>提早連通會有失去該密室的風險。'
  ],
  [
    /Prioritize <strong>5–10% chance to gain an additional Crystal from Vaal Beacons<\/strong>\. Clear every Beacon\./g,
    '優先選擇<strong>「從瓦爾信標額外獲得 5–10% 機率結晶」</strong>詞綴，並清空地圖上的每個信標。'
  ],
  [
    /Place the cards in order, then select <strong>Done in game<\/strong>\. Unused cards expire\./g,
    '依照順序放置卡牌，然後點擊<strong>遊戲中已完成</strong>。未使用的卡牌將會過期消失。'
  ],
  [
    /While your temple grows, run the rooms under <strong>Worth running<\/strong> and leave\. Your next cards come either way\./g,
    '在神廟成長期間，只需探索<strong>值得探索</strong>底下的房間即可離開。無論如何下一輪卡牌都會發放。'
  ],
  [
    /Turn on <strong>Transcendent Progress<\/strong> if you’ve unlocked tier IV\. If the game refuses an upgrade, tap it here and select <strong>Already used Quipolatl here<\/strong>\./g,
    '若已解鎖 IV 階房間，請開啟<strong>超凡進度</strong>。若遊戲中無法升級某房間，請在此點擊該房間並勾選<strong>此處已使用奎波拉托</strong>。'
  ],
  [
    /Check <strong>After run<\/strong> for likely losses\./g,
    '查看<strong>完成本次探索後</strong>以預覽可能的房間損失。'
  ],
  [
    /Use <strong>Path<\/strong> for new exits or <strong>Edit<\/strong> to correct a tier\./g,
    '使用<strong>道路</strong>修改出口方向，或使用<strong>編輯</strong>修正房間階級。'
  ],
  [
    /Discard one <strong>([^<]+)<\/strong> in game to make room for a better drop\./g,
    '在遊戲中捨棄一個 <strong>$1</strong>，以騰出空間給更好的掉落物。'
  ],
  [
    /Tap a tile to set its room and tier\. Pick a brush to place the same room several times\.<span class="desktop"> Right-click to remove a tile\.<\/span>/g,
    '點擊格子以設定房間與階級。選擇筆刷可連續放置相同房間。<span class="desktop">按右鍵可移除格子。</span>'
  ],
  [
    /Stacking more than three of the same room[\s\S]*?strong farm\./g,
    '堆疊超過三個相同房間現在獲得的加成會變弱，因此<strong>我們基於「蛇形架構」修訂了策略</strong>。在模擬測試中，新版本的效率僅比削弱前低 16%，神廟依然是非常強力的刷圖玩法。'
  ],
  [
    /Snake is on by default\.[\s\S]*?in (<button[^>]*>)[^<]+(<\/button>)\./g,
    '<strong>蛇形策略預設為開啟。</strong>在建造完整長鏈之前，請先取得全部 36 點神廟輿圖天賦。你可以隨時在 $1設定$2 中關閉它。'
  ]
]


// 2. 靜態完整詞庫（長句優先匹配，避免被短詞拆解）
const exactDict = {
  // 網頁標題與導覽
  'Temple Solver': '神廟解算器',
  'Path of Exile 2': '流亡黯道 2',
  'Unofficial Path of Exile 2 companion': '非官方《流亡黯道 2》輔助工具',
  'Saved on this device': '已儲存在此裝置',
  'Could not save. Keep this tab open.': '無法儲存，請保持此分頁開啟。',
  'Temple board': '神廟版面',
  'Temple progress': '神廟進度',
  'Entrance': '入口',
  'Paste screenshot': '貼上截圖',
  'Build a Layout': '建立配置',
  'Quick guide': '快速指南',
  'Back to solver': '返回解算器',
  'Temple menu': '神廟選單',
  'Settings': '設定',
  'Menu': '選單',
  'Try example': '試用範例',
  'Load example': '載入範例',
  'Try a sample turn?': '要試用範例回合嗎？',
  'Load a sample layout with six cards and two medallions. Lock it to try the solver.': '載入包含六張卡牌與兩個勳章的範例配置。鎖定配置後即可體驗解算器。',
  'Start over': '重新開始',
  'Start over?': '確定要重新開始嗎？',
  'Clear the layout, cards and medallions.': '清除目前的版面配置、卡牌與勳章。',
  'This only changes your saved board here. You can undo it until you close or reload this tab.': '這只會變更此處儲存的版面。在關閉或重新整理此分頁前，你都可以按復原鍵還原。',
  'Cancel': '取消',
  'Done': '完成',
  'Close': '關閉',
  'Save': '儲存',
  'Save settings': '儲存設定',
  'Reset run history': '重設執行紀錄',
  'Got it': '知道了',

  // 步驟與視圖切換
  'Setup': '設定版面',
  'Plan': '規劃',
  'Review': '確認',
  'Current': '目前',
  'This turn': '本回合',
  'After run': '完成本次探索後',
  'After Atziri': '擊敗阿茲里後',
  'Future route': '未來路線',
  'Boss route': '首領路線',
  'Current layout': '目前配置',
  'Your layout': '你的配置',
  'Your temple': '你的神廟',
  'Turn details': '回合詳細資訊',
  'Preview': '預覽',
  'Mark tiles': '標記格子',
  'Rewards': '獎勵',
  'Place Architect': '放置建築師',
  'Move Architect': '移動建築師',
  'Cancel move': '取消移動',
  'After changes': '變更後',
  'Estimated bonuses': '預估加成',
  'After this turn': '本回合結束後',
  'Current bonuses': '目前加成',
  'Estimated modifiers': '預估詞綴',
  'Projected modifiers': '預估詞綴',
  'Modifiers': '詞綴',

  // builder.mjs 配置建立器完整詞庫
  'Layout board': '配置版面',
  'Layout bonuses': '配置加成',
  'Tap a green tile': '點擊綠色格子放置',
  'Tap a room to change it': '點擊已放置的房間進行修改',
  'One per temple': '每座神廟限放一間',
  'No tile fits yet': '目前沒有可放置的位置',
  'Optional. Mark where you want him to end up.': '可選項目。標記你希望建築師最終停留的位置。',
  'Clear layout': '清空配置',
  'Bonuses': '預期加成',
  'Place a room to get your code.': '放置至少一個房間以產生配置代碼。',
  'Copy': '複製',
  'Copied': '已複製',
  'Copy code': '複製代碼',
  'Use this layout': '套用此配置',
  'Couldn’t save your draft. Copy the code to keep it.': '無法儲存草稿，請複製代碼以保存配置。',
  'Replace with': '替換為',
  'The entrance stays where it is.': '神廟入口位置固定，無法移動或移除。',
  'Select the code and copy it.': '請手動選取代碼並複製。',
  'Layout cleared. Undo brings it back.': '已清空配置（按復原鍵可還原）。',

  // capture.mjs 截圖辨識與確認視窗完整詞庫
  'Check screenshot': '檢查截圖結果',
  'Temple': '神廟版面',
  'I rerolled in game': '我已在遊戲中重骰',
  'Tap a tile or slot to correct it.': '點擊任一格子或欄位可手動修正。',
  'Try another': '重新選擇截圖',
  'Apply & solve': '套用並解算',
  'Apply only': '僅套用',
  'Review changes': '確認變更內容',
  'Apply screenshot': '套用截圖',
  'One unseen tile stays unchanged.': '有 1 個未拍到的格子將保持不變。',
  'Covered tiles stay unchanged. Close the tooltip and paste again for a full scan.': '被提示框遮擋的格子將保持不變。請關閉提示框後重新貼上截圖以進行完整掃描。',
  'Cropped list. Select to replace the saved list.': '列表不完整，勾選後將覆蓋目前儲存的列表。',
  'For the next turn, finish the boss steps first.': '若要進入下一回合，請先完成首領戰步驟。',
  'You already have a Sacrificial Chamber. For the red card, choose Sacrifice Room.': '版面上已有獻祭密室。若為紅色卡牌，請選擇「獻祭房」。',
  'Check for duplicate chambers or invalid cards.': '請檢查是否有重複的密室或無效卡牌。',
  'Paste or drop a screenshot of the Temple Console': '在此貼上或拖曳神廟控制台的遊戲截圖',
  'Paste or drop a screenshot of the Architect’s console': '在此貼上或拖曳建築師控制台的遊戲截圖',
  'Select a card in game first so the tiles light up.': '請先在遊戲中選取一張卡牌，讓可放置的格子亮起。',
  'Keep the entrance or Atziri in view. Select a Path card in game if you have one.': '請確保畫面包含入口或阿茲里密室。若手上有道路卡牌，請先在遊戲中選取它。',
  'Use clipboard': '從剪貼簿貼上',
  'Upload screenshot': '上傳截圖',
  'Processed on this device. Images aren’t saved.': '所有辨識皆在本機裝置處理，不會儲存或上傳圖片。',
  'Reading screenshot': '正在辨識截圖',
  'Looking for tiles, cards and medallions…': '正在掃描房間格子、卡牌與勳章⋯',
  'This file doesn’t open as a picture. Save it as a PNG or JPEG.': '此檔案無法作為圖片開啟，請另存為 PNG 或 JPEG 格式。',
  'The room icons didn’t load. Check your connection and try again.': '房間圖示尚未載入完成，請檢查網路連線後重試。',
  'Your browser scrambles pictures to stop tracking. Allow canvas for this page or use another browser.': '你的瀏覽器啟用了防追蹤畫布干擾功能，請允許此網頁讀取畫布或改用其他瀏覽器。',
  'This picture is too small to read. Use the original, not a preview.': '圖片解析度過低無法辨識，請使用原始截圖而非縮圖。',
  'Many tiles are hard to read. Use the original screenshot and turn HDR off.': '許多格子過暗或過曝難以辨識，請關閉 HDR 並使用原始遊戲截圖。',
  'Copy a screenshot first, or choose a file.': '請先複製遊戲截圖，或直接選擇圖片檔案。',
  'Clipboard unavailable. Paste with Ctrl+V or choose a file.': '無法讀取剪貼簿，請直接按 Ctrl+V 貼上或選擇檔案。',
  'This file is over 150 MB. Crop it to the game or save it as a JPEG.': '檔案超過 150 MB，請裁切至遊戲畫面或轉存為 JPEG 格式。',
  'Couldn’t read this picture. Reload the page and try again.': '無法辨識此圖片，請重新整理網頁後再試一次。',
  'Your board now matches the screenshot too.': '你的神廟版面也已同步更新為截圖內容。',
  'No temple found. Show the whole board with Atziri or the entrance in view.': '找不到神廟版面，請截取包含入口或阿茲里密室的完整版面。',
  'These are your own room cards. Paste a screenshot of the Architect’s console.': '這張截圖顯示的是你自己的手牌，請貼上建築師控制台的截圖。',
  'You already used this console. Paste again once the run is over.': '你已經使用過此控制台了，請等本次探索結束後再貼上截圖。',
  'The Architect isn’t connected on your board. Check your layout, then paste again.': '版面上的建築師尚未連通，請檢查配置後再重新貼上截圖。',
  'No offered cards or lit tiles found. Select a card in game, then paste again.': '未偵測到提供的卡牌或亮起格子，請在遊戲中選取一張卡牌後再貼上。',
  'No offered cards found. Tap the ones you see.': '未偵測到提供的卡牌，請手動點選畫面上出現的卡牌。',
  'No lit tiles found. Select a card in game and paste again, or mark them yourself.': '未偵測到亮起的格子，請在遊戲中選取一張卡牌後重貼，或手動標記格子。',
  'The card list is cut off. Check for missing cards.': '卡牌列表被截斷，請檢查是否有遺漏的卡牌。',
  'Part of the board is covered. Check for lit tiles there.': '部分版面被遮擋，請檢查該區域是否有亮起的格子。',
  'Check tile': '請確認此格',
  'Hidden by tooltip': '被提示框遮擋',
  'Original slot': '原始截圖欄位',
  'Choose…': '請選擇⋯',
  'Empty tile': '設為空格',
  'Keep saved tile': '保留原本儲存的格子',
  'Path type': '道路類型',
  'Path card': '一般道路卡牌',

  // 勳章名稱與效果
  'Quipolatl': '奎波拉托',
  'Raises a room’s tier by 1': '使一個房間階級提升 1 階',
  'Juatalotli': '華塔洛特利',
  'Protects a room from destabilisation': '保護一個房間免於下次不穩定化',
  'Puhuarte': '普華特',
  'Rerolls offered room cards': '重骰提供的房間卡牌',
  'Estazunti': '埃斯塔尊提',
  'Adds a reward slot at the Architect': '在建築師控制台增加 1 個獎勵欄位',
  'Hayoxi': '哈約克西',
  'Rerolls a placed reward room': '重骰已放置的受限獎勵房間',
  'Uromoti': '烏洛莫提',
  'Places a specific room': '放置指定的房間',
  'Uromoti · any room': '烏洛莫提 · 任意房間',
  'Zantipi': '贊提皮',
  'Adds a random Waystone modifier': '增加一條隨機換界石詞綴',
  'Random Waystone mod': '隨機換界石詞綴',

  // wishes.mjs 完整靜態原因句庫
  'A new draw when your cards don’t reach the boss.': '當手牌無法連通首領時，可重抽一輪新卡牌。',
  'Keeps the loose end of your road for one run.': '在一次探索中保留道路末端的格子不消失。',
  'A new draw can bring the Smithy or Golem Works you need.': '重抽一輪新卡牌有機會拿到所需的鍛造廠或魔像工坊。',
  'Protects your best Smithy for one run.': '在一次探索中保護你最高階的鍛造廠。',
  'A new draw when your cards don’t fit the layout.': '當手牌不符合目標配置時，可重抽一輪新卡牌。',
  'Protects a room of your layout for one run.': '在一次探索中保護你目標配置裡的房間。',
  'A new draw when your cards don’t fit.': '當手牌沒有合適位置可放時，可重抽一輪新卡牌。',
  'Protects your best room for one run.': '在一次探索中保護你最有價值的房間。',
  'One more reward tile at the Architect, so Royal Access lands closer more often.': '在建築師控制台多出 1 個獎勵格，讓王室通道密室更容易出現在較近的位置。',
  'One more reward tile at the Architect.': '在建築師控制台多出 1 個獎勵格。',
  'Rerolls an Architect reward you don’t need.': '重骰一個你不需要的建築師獎勵房間。',
  'Doesn’t close a gap': '無法補上路線缺口',
  'No use for your Smithies': '對你的鍛造廠沒有幫助',
  'Not needed in your layout': '你的目標配置不需要此房間',
  'No good spot for it': '目前沒有適合放置的位置',
  'Eight mods active': '已達 8 條詞綴上限',
  'Limit reached': '已達設定上限',
  'Waystone mods off': '換界石詞綴已關閉',
  'Spare copy': '多餘的複本',
  'No help in Rush': '在速通策略中沒有幫助',
  'No reward to reroll': '沒有可重骰的獎勵房間',
  'No Architect fight planned': '目前沒有計畫討伐建築師',

  // 屬性詞綴標籤 (engine.mjs labels)
  'Monster item rarity': '怪物物品稀有度',
  'Monster packs': '怪物群數量',
  'Rare monsters': '稀有怪物數量',
  'Magic monsters': '魔法怪物數量',
  'Unique monsters': '傳奇怪物強化',
  'Chest rarity': '寶箱稀有度',
  'Rare chests': '稀有寶箱數量',
  'Rare monster effectiveness': '稀有怪物強化',
  'Rare monster modifiers': '稀有怪物額外詞綴',
  'Experience gained': '經驗值獲取',
  'Gold found': '金幣掉落量',
  'Golem effectiveness': '魔像強化',
  'Construct effectiveness': '構裝體強化',
  'Humanoid effectiveness': '人形怪物強化',
  'Rare effectiveness': '稀有怪物效果',

  // 版面操作與編輯
  'Match your temple': '比對你的神廟',
  'Update your temple': '更新你的神廟',
  'Set your Temple Atlas progress': '設定你的神廟輿圖進度',
  'Lock layout': '鎖定配置',
  'Edit layout': '編輯配置',
  'Edit this layout': '編輯此配置',
  'Change layout': '變更配置',
  'Edit': '編輯',
  'Move': '移動',
  'Undo': '復原',
  'Redo': '重做',
  'Zoom in': '放大',
  'Fit board': '符合版面',
  'Pick a brush': '選擇筆刷',
  'Pick brush': '選擇筆刷',
  'Room brushes': '房間筆刷',
  'Eraser': '橡皮擦',
  'Erase': '擦除',
  'Remove': '移除',
  'Replace': '替換',
  'Place': '放置',
  'Tier': '階級',
  'Remove this tile?': '要移除此格子嗎？',
  'Disconnected rooms': '未連接的房間',
  'These rooms don’t connect to the entrance at E9, so they give no bonuses. If they connect in game, check the rooms and Path exits here.': '這些房間未連接至 E9 入口，因此不會提供任何加成。若遊戲中已連通，請檢查此處的房間與道路出口方向。',
  'Rebuilt after a run': '探索後已重建',
  'When a run hits a road tile you still need, the game rebuilds it. It still connects, but takes no new Paths.': '當探索影響到你仍需要的道路格子時，遊戲會自動重建它。它依然保持連通，但無法再連接新的道路。',
  'Match the Path exits': '比對道路出口',
  'Keep the southwest exit open for the entrance.': '請保留西南方出口以連接神廟入口。',
  'Match the diagonal exits shown on your card.': '請比對你卡牌上顯示的斜向出口。',
  'Protected for the next destabilisation.': '在下次不穩定化時受到保護。',
  'Upgraded with Quipolatl.': '已使用奎波拉托升級。',
  'Already used Quipolatl here': '此處已使用奎波拉托',
  'Turn into a Path': '轉換為道路',
  'Saved for later.': '保留供後續使用。',
  'This room is connected. You can lose it when you leave, even if you skip it.': '此房間已連通。離開神廟時可能會失去它，即使你跳過不打也一樣。',
  'This Path isn’t part of your layout. It helps you reach new tiles or takes a loss for your rooms.': '此道路不在你的目標配置中，它用來協助連接新格子或幫核心房間吸收損失。',
  'This room isn’t part of your layout. Spare rooms take some of the losses.': '此房間不在你的目標配置中，備用房間可協助分擔探索後的損失。',

  // 策略選擇與說明
  'Select Strategy:': '選擇策略：',
  'Full Temple': '完整神廟',
  'Smithies': '鍛造廠',
  'Atziri Rush': '阿茲里的速通',
  'Custom': '自訂',
  'Snake on': '蛇形策略：開',
  'Snake off': '蛇形策略：關',
  'Turn Snake on': '開啟蛇形策略',
  'Snake strategy': '蛇形策略',
  'Build one long chain for monster drops, chests and Infusers. Leave the Architect alive once connected.': '建造一條長鏈以最大化怪物掉落、寶箱與灌注器收益。連通後請保留建築師存活。',
  'Pick rooms for loot and bonuses without following a fixed route. Turn Snake on in Settings to build a long chain.': '不依循固定路線，單純挑選高收益與高加成房間。若要建造長鏈，請在設定中開啟蛇形策略。',
  'Sell Vaal Infusers from tier III and IV Smithies. Tier IV bosses drop extras. No crafting required.': '從 III 階與 IV 階鍛造廠取得瓦爾灌注器出售。IV 階首領會額外掉落灌注器，無需準備裝備製作。',
  'Reach Atziri quickly for Zerphi’s Infamy and Atziri’s Communion. Pick up loot along the way.': '快速抵達阿茲里處以刷取「澤菲的惡名」與「阿茲里的共融」，並順路拾取沿途戰利品。',
  'Follow your own layout. Build one or paste a code to see which rooms to place next.': '依照你自己的配置建造。建立新配置或貼上代碼，解算器會提示下一步該放哪裡。',
  'Add your layout': '新增你的配置',
  'Paste a code and the solver will build toward it, one hand at a time.': '貼上配置代碼，解算器會逐回合朝此配置建造。',
  'Layout code': '配置代碼',
  'Paste': '貼上',
  'Layout': '配置進度',

  // 卡牌、勳章與解算控制
  'Room cards': '房間卡牌',
  'Clear cards': '清空卡牌',
  'Tap a card for each copy you drew.': '點擊你抽到的每張卡牌（可重複點擊）。',
  'Enter replacement cards': '輸入替換後的新卡牌',
  'Medallions': '勳章',
  'Add Medallion...': '新增勳章⋯',
  'Add only the medallions you have in game.': '僅新增你目前在遊戲中持有的勳章。',
  'Solve turn': '解算本回合',
  'Solve now': '立即解算',
  'Solve rush': '解算速通路線',
  'Solve rewards': '解算獎勵',
  'Done in game': '遊戲中已完成',
  'Rerolled in game': '已在遊戲中重骰',
  'Skip reroll': '跳過重骰',
  'Cards': '卡牌',
  'Check': '檢查',
  'Keep it': '保留',
  'Discarded it': '已捨棄',
  'Not yet': '還沒',
  'Used it': '已使用',
  'Yes, I ran it': '是，我已探索',
  'Skipped the fight': '已跳過戰鬥',
  'Architect defeated': '已擊敗建築師',
  'Atziri defeated': '已擊敗阿茲里',
  'Connect the Architect first': '請先連接建築師房間',
  'Nothing changed': '沒有變化',
  'No changes needed.': '不需要變更。',
  'Matches my temple': '符合我的神廟',
  'Don’t open the temple yet.': '先不要開啟神廟。',
  'Connect Atziri’s door at E1 first.': '請先連接位於 E1 的阿茲里之門。',
  'Already ran?': '已經探索過了嗎？',
  'Did you already run this temple?': '你已經探索過這座神廟了嗎？',
  'This clears unconfirmed cards and keeps your medallions. Next, mark what changed on your board.': '這會清除未確認的卡牌並保留你的勳章。接著請在版面上標記探索後的變化。',

  // 提示與狀態標籤
  'Place in this order': '依照此順序放置',
  'These take the losses': '這些房間會優先消失',
  'Preserve these rooms': '保留以下房間',
  'Look for': '優先尋找',
  'Worth running': '值得探索',
  'Run for space': '清出空間',
  'No room fits. Check what clears when you close the temple.': '沒有任何房間放得下了。關閉神廟後查看哪些格子會被清除。',
  'Keep your farm': '保住你的農場',
  'Skip the bosses. Check what clears after a normal run.': '跳過首領戰，查看一般探索後會清除哪些格子。',
  'Lower the room target ': '調低目標房間數 ',
  'Rush again': '再次速通',
  'Back to this turn': '返回本回合',
  'Show this turn': '顯示本回合',
  'Before this turn.': '本回合開始前。',
  'What you’re building toward.': '目前正在朝此目標建造。',
  'Preview only. These moves depend on which rooms survive and which cards you draw.': '僅供預覽。實際步驟取決於哪些房間存活以及你抽到什麼卡牌。',
  'No more placements for this route.': '此路線已無更多需要放置的房間。',
  'Check the result in game before your next turn.': '請在遊戲中確認結果，再開始下一回合。',
  'No forced room losses.': '沒有強制損失的房間。',
  'Preview device use': '預覽裝置使用結果',
  'Used': '已使用',
  'Skipped': '已跳過',
  'Lost': '已消失',
  'Moves': '移動位置',
  'At risk': '有消失風險',
  'Becomes a Path': '變為道路',
  'Removed': '已移除',
  'Added': '已新增',
  'Rebuilt': '已重建',
  'Converted': '已轉換',
  'Updated · ': '已更新 · ',
  'Expected change · ': '預期變更 · ',
  'Selected · ': '已選取 · ',
  'Empty': '空格',
  ' · Protected': ' · 受保護',
  ' · Disconnected': ' · 未連接',
  ' · Saved for later': ' · 保留供後續使用',
  'Only to sacrifice it': '僅用於獻祭',
  'Temporary': '臨時道路',
  'Spare room': '備用房間',
  'Use Uromoti first': '請先使用烏洛莫提',
  'Sacrifice Room card': '獻祭房卡牌',
  'Keep all your tiles': '保留所有格子',
  'Not offered in game': '遊戲中未出現此選項',
  'Won’t fit in game?': '遊戲中放不下？',
  'Won’t fit in game': '遊戲中放不下',
  'Estimated change': '預估變化',
  'Room changes': '房間變化',
  'Unused cards': '未使用的卡牌',
  'Cards to reroll': '要重骰的卡牌',
  'Saved medallions': '保留的勳章',
  'Estimate only · Random losses may vary.': '僅供估算 · 隨機損失可能有所不同。',
  'Room estimate': '房間數量估算',
  'Rebuild needed': '需要重建',
  'Room target met': '已達成房間目標',
  'Growth stalled': '成長停滯',
  'Farming pace': '刷圖節奏設定',
  'Target rooms': '目標房間數',
  'Crystals per map': '每張地圖結晶數',
  'Minutes per map': '每張地圖耗時（分鐘）',
  'Minutes per temple': '每次神廟耗時（分鐘）',
  'Check the values above.': '請檢查上方輸入的數值。',
  'This estimates time to your room target. Smithy tiers depend on the cards and medallions you find.': '此功能預估達成目標房間數所需的時間。鍛造廠階級則取決於你獲得的卡牌與勳章。',

  // 建築師控制台與獎勵
  'Xipocado’s Console': '希波卡多的控制台',
  'Before Doryani': '多里亞尼之前',
  'Below 75': '75 等以下',
  'Level 75+': '75 等以上',
  'Secrets of the Ancients': '先祖之秘',
  'Offered cards': '提供的卡牌',
  'Highlighted tiles': '亮起的格子',
  'Mark each highlighted tile once.': '請標記每個亮起的格子（各一次）。',
  'Mark the lit tiles': '標記亮起的格子',
  'Edit tiles': '編輯格子',
  'Finish turn': '結束本回合',
  'Skip rewards': '跳過獎勵',
  'Finishing this turn clears your current hand.': '結束此回合將會清空你目前的手牌。',
  'Paste a screenshot with a card selected, or enter every card yourself.': '貼上已選取某張卡牌的遊戲截圖，或手動點選所有提供的卡牌。',
  'Optional': '可選獎勵',
  'Swap': '替換',
  'Only for a valuable unique': '僅在出現高價值傳奇時選擇',
  'Only if you plan to fight Atziri': '僅在計畫討伐阿茲里時選擇',
  'Skip Royal Access. None of these tiles are safe for it.': '請跳過王室通道密室，這些格子對它來說都不安全。',
  'Don’t connect Royal Access until you can reach E1.': '在能抵達 E1 之前，請勿連接王室通道密室。',

  // 換界石 Zantipi
  'Try one': '試用一個',
  'Active modifiers': '目前生效詞綴',
  'Limit': '上限',
  'Off': '關閉',
  'Runs until one expires': '距離詞綴過期剩餘探索次數',
  'Each copy adds a random Waystone modifier. Start with one if you clear comfortably.': '每使用一個會增加一條隨機換界石詞綴。若刷圖輕鬆可先從 1 個開始。',
  'Modifiers reroll each opening. You lose one every 10 runs. Match the count in game if needed.': '每次開啟神廟都會重骰詞綴，每探索 10 次會減少 1 條。必要時請手動與遊戲內數量同步。',
  'Use up to your limit on regular runs. Save copies during Rush and boss fights.': '一般探索時可使用至設定上限；速通或打首領時請保留。',
  'Free a slot': '騰出勳章欄位',

  // 神廟輿圖與指南
  'Temple Atlas': '神廟輿圖',
  'Temple Atlas progress': '神廟輿圖進度',
  'I have all 36 points': '我已取得全部 36 點',
  'All points earned · Undo': '已取得全部點數 · 復原',
  'Still earning points?': '還在累積天賦點數？',
  'Mark the passives you have in game.': '勾選你已在遊戲中點出的核心天賦。',
  'Transcendent Progress · Tier IV': '超凡進度 · 解鎖 IV 階',
  'Royal Prerogative · 15% survival': '王權特許 · 15% 保留機率',
  'Atziri’s Assets': '阿茲里的資產',
  'Offerings': '祭品',
  'Vaal Unique': '瓦爾傳奇物品',
  'Designs': '藍圖',
  'Medallion': '勳章',
  'Wealth': '財富',
  'Temple Currency': '神廟通貨',
  'Heirlooms': '傳家寶',
  '20% extra Atziri Unique': '額外 20% 阿茲里傳奇掉落',
  'Six points to the keystone': '通往核心天賦的 6 點路徑',
  'Reduced Destabilisation': '降低不穩定化',
  'Training and Preparation': '訓練與準備',
  'Bloodrite Vestments': '血祭法衣',
  'Full allocation in game': '遊戲內完整天賦配置圖',
  'Which medallions should I keep?': '我該保留哪些勳章？',
  'Where does the loot come from?': '戰利品主要來自哪裡？',
  'Build a Snake in Full Temple': '在完整神廟中建造蛇形長鏈',
  'Follow your own layout': '依循自訂配置建造',
  'Too many Paths?': '道路太多怎麼辦？',
  '1. Earn all 36 Temple points': '1. 取得全部 36 點神廟天賦',
  '2. Charge the console': '2. 為控制台充能',
  '3. Build for loot': '3. 以獲取戰利品為目標建造',
  '4. Keep the valuable rooms': '4. 保留有價值的房間',

  // 房間與地形名稱
  'Atziri’s Chamber': '阿茲里密室',
  'Architect’s Chamber': '建築師密室',
  "Architect's Chamber": '建築師密室',
  'Royal Access Chamber': '王室通道密室',
  'Water': '水域',
  'Mountain': '山地',
  'Grass': '草地',
  'Forest': '森林',
  'Swamp': '沼澤',
  'Desert': '沙漠',
  'Path': '道路',
  'Garrison': '駐軍房',
  'Commander': '指揮官房',
  'Armoury': '軍械庫',
  'Smithy': '鍛造廠',
  'Spymaster': '間諜首領',
  'Legion Barracks': '軍團兵營',
  'Synthflesh Lab': '合成血肉實驗室',
  'Flesh Surgeon': '血肉外科醫師',
  'Transcendent Barracks': '超凡兵營',
  'Golem Works': '魔像工坊',
  'Alchemy Lab': '鍊金實驗室',
  'Thaumaturge': '奇術師',
  'Corruption Chamber': '腐化密室',
  'Sacrificial Chamber': '獻祭密室',
  'Generator': '發電機房',
  'Treasure Vault': '寶藏密庫',
  'Sacrifice Room': '獻祭房',
  'Currency Vault': '通貨密庫',
  'Kishara’s Vault': '基莎拉密庫',
  'Lineage Gems Vault': '血脈寶石密庫',
  'Vault of Reverence': '虔敬密庫',
  'Augments Vault': '符文增幅密庫',
  'Tablets Vault': '碑牌密庫',
  'Ancient Reliquary Vault': '遠古聖物密庫',
  'Extraction Chamber': '萃取密室',
  'Terraforming · Water': '地貌改造 · 水域',
  'Terraforming · Mountain': '地貌改造 · 山地',
  'Terraforming · Grass': '地貌改造 · 草地',
  'Terraforming · Forest': '地貌改造 · 森林',
  'Terraforming · Swamp': '地貌改造 · 沼澤',
  'Terraforming · Desert': '地貌改造 · 沙漠',

  // 房間說明
  'Adds monster packs.': '增加怪物群。',
  'Makes rares tougher and improves their drops.': '強化稀有怪物，並提升其掉落物。',
  'Boosts humanoid monsters and upgrades Garrisons and Legion Barracks.': '強化人形怪物，並升級駐軍房與軍團兵營。',
  'Raises chest rarity.': '提高寶箱稀有度。',
  'Adds rare monsters.': '增加稀有怪物。',
  'Adds magic monsters.': '增加魔法怪物。',
  'Boosts unique monsters.': '強化傳奇怪物。',
  'Monsters drop rarer items.': '怪物會掉落更稀有的物品。',
  'Adds rare chests.': '增加稀有寶箱。',
  'Boosts constructs.': '強化構裝體。',
  'Adds monster item rarity.': '提高怪物物品稀有度。',
  'Adds monster packs. Place beside a Spymaster for Legion Barracks or a Synthflesh Lab for Transcendent Barracks.': '增加怪物群。放置在間諜首領旁可轉化為軍團兵營；放置在合成血肉實驗室旁可轉化為超凡兵營。',
  'Makes rares tougher and improves their drops. Place two or three Garrisons or Transcendent Barracks next to it to raise its tier.': '強化稀有怪物並改善其掉落物。將兩至三間駐軍房或超凡兵營放在旁邊，可提高此房間階級。',
  'Raises chest rarity. At tier III or IV, take a Vaal Infuser to sell. Tier IV bosses drop extras. Crafting here risks corruption.': '提高寶箱稀有度。達到 III 或 IV 階時，可取得瓦爾灌注器出售。IV 階首領會額外掉落物品。在此處製作物品有腐化風險。',
  'Boosts Generators, both labs, Flesh Surgeons and Transcendent Barracks. Converts Garrisons into Legion Barracks.': '強化發電機房、兩種實驗室、血肉外科醫師與超凡兵營。可將駐軍房轉化為軍團兵營。',
  'Adds rare monsters. A Garrison next to a Spymaster becomes Legion Barracks at tier II. It can’t connect to a Commander.': '增加稀有怪物。位於間諜首領旁的駐軍房會在 II 階時轉化為軍團兵營。此房間無法連接指揮官房。',
  'Increases experience from monsters and converts adjacent tier I Garrisons into Transcendent Barracks.': '提高怪物提供的經驗值，並將相鄰的 I 階駐軍房轉化為超凡兵營。',
  'Adds magic monsters. A Garrison next to a Synthflesh Lab becomes Transcendent Barracks at tier II. It helps upgrade Commanders.': '增加魔法怪物。位於合成血肉實驗室旁的駐軍房會在 II 階時轉化為超凡兵營，也能協助升級指揮官房。',
  'Boosts unique monsters. Matches the highest adjacent Synthflesh Lab tier.': '強化傳奇怪物。階級會與相鄰最高階的合成血肉實驗室一致。',
  'Boosts Garrisons, Commanders, Armouries, Smithies and Legion Barracks.': '強化駐軍房、指揮官房、軍械庫、鍛造廠與軍團兵營。',
  'Monsters drop rarer items. Tier III adds gold. The tier IV boss drops extra Soul Cores, but the fight can cost you the Lab.': '怪物會掉落更稀有的物品。III 階會額外提供金幣。IV 階首領會額外掉落靈魂核心，但戰鬥可能導致失去此實驗室。',
  'Boosts Corruption Chambers, Treasure Vaults and the Sacrificial Chamber. Matches the adjacent Sacrificial Chamber’s tier.': '強化腐化密室、寶藏密庫與獻祭密室。階級會與相鄰的獻祭密室一致。',
  'Gives rare monsters a chance to gain an extra modifier. Contains a Corruption Altar.': '稀有怪物有機會獲得額外詞綴。內含腐化祭壇。',
  'Adds rare chests. Use a Sacrifice Room card to raise its tier.': '增加稀有寶箱。使用獻祭房卡牌可提高此房間階級。',
  'Boosts constructs. Connected Paths carry power to nearby Smithies, Golem Works, Synthflesh Labs and Transcendent Barracks.': '強化構裝體。相連的道路會將能量傳送至附近的鍛造廠、魔像工坊、合成血肉實驗室與超凡兵營。',
  'Adds monster item rarity. Nearby rooms determine the chests. Opening the central vault costs the room.': '提高怪物物品稀有度。寶箱內容取決於附近房間。開啟中央密庫會使此房間消失。',
  'Removes one tile that nothing else hangs on and raises the Sacrificial Chamber by a tier.': '移除一個不會導致其他房間斷線的格子，並使獻祭密室提升一階。',
  'Defeat the Architect to unlock the console for restricted rooms.': '擊敗建築師以解鎖受限房間的控制台。',
  'Complete the ritual to open Atziri’s door at E1. Only connect this room when you can also reach E1.': '完成儀式以開啟 E1 的阿茲里之門。只有在能同時抵達 E1 時才連接此房間。',
  'Kishara’s Vault contains currency chests. Loot them as soon as you can reach them.': '基莎拉密庫內含通貨寶箱。抵達後請盡快拾取。',
  'Vault of Reverence contains a Lineage Support Gem.': '虔敬密庫內含血脈輔助寶石。',
  'Jiquani’s Vault contains a Rune Cache.': '吉卡尼密庫內含符文寶箱。',
  'Tablet Research Vault lets you corrupt a tablet.': '碑牌研究密庫可讓你腐化一個碑牌。',
  'Contains the unique item shown on the card.': '內含卡牌上顯示的傳奇物品。',
  'Recover socketed augments by destroying an item.': '摧毀物品以取回已鑲嵌的增幅物。',
  'The temple counts as a Water area.': '神廟會被視為水域。',
  'The temple counts as a Mountain area.': '神廟會被視為山地。',
  'The temple counts as a Grass area.': '神廟會被視為草地。',
  'The temple counts as a Forest area.': '神廟會被視為森林。',
  'The temple counts as a Swamp area.': '神廟會被視為沼澤。',
  'The temple counts as a Desert area.': '神廟會被視為沙漠。',
  'Tools': '工具',
  'Dismiss': '關閉',
  'Reset': '重設',
  'Clear': '清除',
  'Back': '返回',
  'Next': '下一步',
  'Previous': '上一步',
  'Search': '搜尋',
}

// 3. 動態句型正則規則（完整覆蓋 builder.mjs、capture.mjs、wishes.mjs、app.mjs、engine.mjs 所有動態組合句）
const regexRules = [
  [/^Plan turn (\d+)$/, '規劃第 $1 回合'],
  [/^Turn (\d+) plan$/, '第 $1 回合計畫'],
  [/^Turn (\d+)$/, '第 $1 回合'],
  [/^Step (\d+) · /, '步驟 $1 · '],
  [/^Upgrade ([I|V]+) → ([I|V]+) · /, '升級 $1 → $2 · '],
  [/^Upgrade (.+)$/, '升級 $1'],
  [/^Sacrifice (.+) · /, '獻祭 $1 · '],
  [/^Sacrifice this (.+)$/, '獻祭此 $1'],
  [/^Boss route · /, '首領路線 · '],
  [/^(.+) removed · /, '$1 已移除 · '],
  [/^(.+) in your layout$/, '目標配置中的 $1'],
  [/^(\d+) \/ 81 tiles$/, '$1 / 81 格'],
  [/^(\d+) disconnected$/, '$1 個未連接房間'],
  [/^Highlighted tiles · (\d+)$/, '已標記格子 · $1'],
  [/^(Building|Farming|Expanding|Complete) · (\d+)\/(\d+)$/, (_, stage, cur, max) => {
    const map = { Building: '建造中', Farming: '刷圖期', Expanding: '擴建中', Complete: '已完成' }
    return `${map[stage] || stage} · ${cur}/${max}`
  }],
  [/^Levels off near (\d+) rooms?$/, '數量在接近 $1 個房間時趨於穩定'],
  [/^Map estimate · (\d+)\/3 runs$/, '地圖數估算 · 已記錄 $1/3 次探索'],
  [/^≈ (\d+) maps? · (\d+) runs?$/, '約 $1 張地圖 · $2 次探索'],
  [/^(\d+) Paths in the way\? Turn Snake on\.$/, '有 $1 條道路擋路？建議開啟蛇形策略。'],
  [/^(\d+) Paths in the way\? Keep building\.$/, '有 $1 條道路擋路？請繼續建造即可。'],
  [/^(Atziri|Architect) · Door locked$/, '$1 · 大門未開啟'],
  [/^(Atziri|Architect) · Detour needed$/, '$1 · 需要繞道'],
  [/^(Atziri|Architect) · Route open$/, '$1 · 路線已通暢'],
  [/^(Atziri|Architect) · (\d+) gaps?$/, '$1 · 尚缺 $2 格連通'],
  [/^(Atziri|Architect) · (\d+) placements?$/, '$1 · 需放置 $2 步'],
  [/^(\d+) (Smithy|Smithies) · (\d+) tier IV$/, '$1 間鍛造廠 · $3 間 IV 階'],
  [/^\+(\d+) more$/, '+$1 項其他加成'],
  [/^Last (\d+) runs?$/, '最近 $1 次探索'],
  [/^\+([\d.]+) gained · −([\d.]+) lost per run$/, '每次平均增加 +$1 · 減少 −$2'],
  [/^Waystone mods · (\d+)\/8\s*$/, '換界石詞綴 · $1/8 '],
  [/^Medallions · (\d+) \/ 6$/, '勳章 · $1 / 6'],
  [/^Architect defeated · ([A-I]\d)$/, '已擊敗建築師 · $1'],
  [/^Replaces (.+)$/, '替換 $1'],
  [/^(\d+) open slots?$/, '$1 個可用空位'],
  [/^Solves after (\d+) cards?\.$/, '輸入 $1 張卡牌後將自動解算。'],
  [/^Reroll (\d+) cards?$/, '重骰 $1 張卡牌'],
  [/^Show (\d+) later placements$/, '顯示後續 $1 個放置步驟'],
  [/^Protect · (.+)$/, '保護 · $1'],
  [/^Use Zantipi ×(\d+)$/, '使用贊提皮 ×$1'],
  [/^Use Zantipi$/, '使用贊提皮'],
  [/^Remove (.+)$/, '移除 $1'],
  [/^Run these to reach (Atziri|the Architect)$/, '探索以下房間即可抵達$1'],
  [/^Spymaster at risk · (.+)$/, '間諜首領有消失風險 · $1'],
  [/^Place at ([A-I]\d)$/, '放置於 $1'],
  [/^Choose a room · ([A-I]\d)$/, '選擇房間 · $1'],
  [/^Which reward did you roll at ([A-I]\d)\?$/, '你在 $1 骰出了哪種獎勵？'],
  [/^Undo change at ([A-I]\d)$/, '復原 $1 的變更'],
  [/^Empty tile ([A-I]\d)$/, '空格 $1'],
  [/^Links · (.+)$/, '相連房間 · $1'],
  [/^Use Quipolatl · (.+)$/, '使用奎波拉托 · $1'],
  [/^Using the (.+) can cost you this room\.$/, '使用$1可能會導致失去此房間。'],
  [/^Stayed at ([A-I]\d)$/, '停留在 $1'],
  [/^Connected to (.+)\.$/, '已連接至 $1。'],
  [/^Following your layout · (\d+) rooms?$/, '已套用你的配置 · 共 $1 個房間'],

  // builder.mjs 動態句型
  [/^(\d+) rooms?$/, '已放置 $1 個房間'],
  [/^(.+) fits here$/, '可放置 $1'],
  [/^Removing it also clears (.+)\.$/, '移除此房間會同時清除相連的 $1。'],

  // capture.mjs 動態句型
  [/^I followed the plan and finished turn (\d+)$/, '我已照計畫放置並完成第 $1 回合'],
  [/^(\d+) unseen tiles stay unchanged\.$/, '有 $1 個未拍到的格子將保持不變。'],
  [/^Check (\d+) slots?$/, '檢查 $1 個未確認欄位'],
  [/^Check ([A-I]\d)$/, '檢查 $1'],
  [/^Check Card (\d+)$/, '檢查第 $1 張卡牌'],
  [/^Check Medallion (\d+)$/, '檢查第 $1 個勳章'],
  [/^Check slot (\d+)$/, '檢查第 $1 格'],
  [/^Card (\d+)$/, '第 $1 張卡牌'],
  [/^Medallion (\d+)$/, '第 $1 個勳章'],
  [/^(.+) unchanged$/, '$1 保持不變'],
  [/^Couldn’t read card (.+)\. Tap it in the list\.$/, '無法辨識第 $1 張卡牌，請在列表中手動點選。'],

  // wishes.mjs 動態願望清單句型
  [/^Fits at ([A-I]\d) and brings you closer to the boss\.$/, '可放置於 $1，並讓你更接近首領。'],
  [/^Any room that fits at ([A-I]\d) brings you closer to the boss\.$/, '任何能放置於 $1 的房間都能讓你更接近首領。'],
  [/^Fits at ([A-I]\d)\. More Smithies, more Infusers\.$/, '可放置於 $1。越多鍛造廠，就能產出越多灌注器。'],
  [/^Fits at ([A-I]\d)\. It helps the Smithies there\.$/, '可放置於 $1，能協助強化該處的鍛造廠。'],
  [/^Your layout needs it at ([A-I]\d)\.$/, '你的目標配置在 $1 需要此房間。'],
  [/^Fits at ([A-I]\d) and adds bonuses\.$/, '可放置於 $1 並增加神廟加成。'],
  [/^Fits your Snake at ([A-I]\d)\.$/, '符合你位於 $1 的蛇形長鏈路線。'],
  [/^Raises the (.+) at ([A-I]\d) to tier ([I|V]+)\.$/, '將位於 $2 的$1提升至 $3 階。'],
  [/^Adds a Waystone modifier\. You have (\d+) of (\d+)\.$/, '增加一條換界石詞綴（目前已有 $1 / $2 條）。'],
]

function norm(s) {
  return s.replace(/[’']/g, '’').replace(/\s+/g, ' ').trim()
}

const normDict = new Map()
for (const [k, v] of Object.entries(exactDict)) {
  normDict.set(norm(k), v)
}
const sortedEntries = [...normDict.entries()].sort((a, b) => b[0].length - a[0].length)

function translateString(value) {
  if (!value || !value.trim()) return value
  const leading = value.match(/^\s*/)[0]
  const trailing = value.match(/\s*$/)[0]
  let core = norm(value)

  // 1. 優先檢查完整靜態字典匹配
  if (normDict.has(core)) {
    return leading + normDict.get(core) + trailing
  }

  // 2. 其次檢查動態正則句型
  for (const [regex, replacement] of regexRules) {
    if (regex.test(core)) {
      core = core.replace(regex, replacement)
      for (const [en, zh] of sortedEntries) {
        if (en.length >= 4 && core.includes(en)) {
          core = core.split(en).join(zh)
        }
      }
      return leading + core + trailing
    }
  }

  // 3. 僅替換長度 >= 5 的完整詞彙，避免誤傷英文短單字
  for (const [en, zh] of sortedEntries) {
    if (en.length >= 5 && core.includes(en)) {
      core = core.split(en).join(zh)
    }
  }
  return leading + core + trailing
}

function translateHtmlBlock(el) {
  if (!el || !el.innerHTML) return
  let html = el.innerHTML
  let changed = false
  for (const [regex, replacement] of htmlRules) {
    if (regex.test(html)) {
      html = html.replace(regex, replacement)
      changed = true
    }
  }
  if (changed && el.innerHTML !== html) {
    el.innerHTML = html
  }
}

const ATTRS = ['title', 'aria-label', 'aria-description', 'placeholder', 'alt']

function walk(root) {
  if (!root) return

  if (root.nodeType === 1) {
    const selector = 'p, .banner, .rushNote, li, #snakeDetail, [role="status"], [role="region"], aside, header > div'
    const richBlocks = root.matches?.(selector)
      ? [root]
      : [...(root.querySelectorAll?.(selector) || [])]
    for (const block of richBlocks) {
      translateHtmlBlock(block)
    }

  }

  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
  const nodes = []
  while (walker.nextNode()) nodes.push(walker.currentNode)
  for (const node of nodes) {
    if (node.nodeValue.trim()) {
      const old = node.nodeValue
      const next = translateString(old)
      if (next !== old) node.nodeValue = next
    }
  }

  if (root.nodeType === 1) {
    const targets = [root, ...(root.querySelectorAll ? root.querySelectorAll('[title],[aria-label],[aria-description],[placeholder],[alt]') : [])]
    for (const el of targets) {
      for (const attr of ATTRS) {
        if (el.hasAttribute?.(attr)) {
          const old = el.getAttribute(attr)
          const next = translateString(old)
          if (next !== old) el.setAttribute(attr, next)
        }
      }
    }
  }
}

export function enableTraditionalChinese() {
  document.documentElement.lang = 'zh-Hant-TW'
  document.title = '神廟解算器 · 流亡黯道 2'
  const meta = document.querySelector('meta[name="description"]')
  if (meta) {
    meta.content = '規劃《流亡黯道 2》的阿茲里神廟。比對版面、輸入房間卡牌與勳章，預覽下一步放置位置。'
  }

  walk(document.body)

  const observer = new MutationObserver((records) => {
    for (const r of records) {
      if (r.type === 'characterData' && r.target.nodeValue.trim()) {
        const old = r.target.nodeValue
        const next = translateString(old)
        if (next !== old) r.target.nodeValue = next
      }
      for (const n of r.addedNodes || []) {
        if (n.nodeType === 1 || n.nodeType === 3) walk(n)
      }
      if (r.type === 'attributes' && r.target.nodeType === 1) {
        walk(r.target)
      }
    }
  })

  observer.observe(document.body, {
    subtree: true,
    childList: true,
    characterData: true,
    attributes: true,
    attributeFilter: ATTRS,
  })
}
