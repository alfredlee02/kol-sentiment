# 豬髀 KOL 情緒 · 功能清單（v0.1.13）

## 已上線
- 混合池 41 個已審查 KOL（原本 10 + 2026-12-17 擴充 20：elliotrades、CryptoMichNL、davidgokhshtein、DonAlt、CryptoTony__、rektcapital、Trader_XO、TechDev_52、ki_young_ju、MerlijnTrader、cburniske、TedPillows、Anbessa100、TheBTCTherapist、TheRealPlanC、jasonpizzino、CryptoJelleNL、blknoiz06、KoroushAK、IvanOnTech）。SatoshiFlipper／DylanLeClair／Eljaboom 唔入池。擴充名單欄位保留作記錄
- 2026-12-17 再擴充 11 個（審查時內容仍然貼大市）：EmperorBTC、DaanCrypto、Nebraskangooner、KillaXBT、therationalroot、CryptoBullet1、Crypto_Ed_NL、CrypNuevo、TraderMercury、Crypto_Scient、sminston_with。新帳號由 kol-sentiment 自己讀各自 timeline 補近 14 日原創（轉推、回覆唔計）
- 2026-12-17 再加 3 個（用戶提供參考帳號）：Bitebishuqin、crypto_punkX、CryptoFenggebtc。新帳號由 kol-sentiment 自己讀各自 timeline 補近 14 日原創（轉推、回覆他人唔計；引用帖同自己串文回覆照現有做法）。TheBonnieChang、Bitkolbot 唔入池
- 近 14 日覆蓋：44/44 個帳戶齊。v0.1.12 收成一行，移到頁底 BigTechAlert 下面；明細撳先打開。未齊就寫實際覆蓋，例如近 14 日 8/10
- 近 24h / 7d / 14d 帖文語氣比例（偏多／偏空／中性），分類規則 rule-v6（v0.1.13 起唔再喺頁面顯示，分類冇改）
- **KOL 講過嘅價位**（v0.1.6）：另欄價格梯，只標帖文寫明嘅 BTC 目標／支撐／壓力／條件位，連原帖；保留帖內先後，唔壓成多空
- 價位梯圖像化（v0.1.7）：每個價位一行，改用色點（藍目標／綠支撐／紅壓力／黃條件位），點數＝講過次數；撳一行展開帳號、原句同原帖；上面說明收成一行＋一行色點圖例。語氣、覆蓋、原帖、新聞未改
- 拆走先後數字（v0.1.10）：色點入面同撳開明細前面嘅數字都拆走；色點顏色、粒數同排列保留；同一行色點由左至右，同明細由上至下，用同一個次序
- BTC 現價行（v0.1.8）：瀏覽器直接向 Coinbase 公開 API 攞 BTC-USD 現貨價，開頁攞一次，之後每 60 秒更新；喺價位梯按高低插入一行「現價」（橫線＋現價＋價格，冇色點；v0.1.9 拆走現價行外面嘅虛線框，橫線、「現價」同價錢保留）；讀唔到就唔顯示現價行，梯底顯示「讀唔到 BTC 現價」，唔用舊價頂住；sw 唔處理跨網域請求，現價唔會被 cache
- 現價橫線倒數（v0.1.11）：每次成功攞到現價，橫線由滿開始，60 秒內向左縮短；新價到就再變返滿。冇另外加倒數數字
- 原帖列表 + X 連結；可篩偏多／偏空／中性
- BlockBeats 快訊、PANews 快訊，只留「新聞來源」
- BigTechAlert 獨立一欄，唔入 BTC 情緒
- PWA：manifest、sw（cache kol-sentiment-v0.1.13）、圖示
- 第 4 項收埋（v0.1.13）：原帖每條預設一行（@帳號、語氣色標、帖文第一行／第一句、時間），撳開先見全文（仍最多 360 字）同「打開 X」；全部／偏多／偏空／中性篩選保留，轉篩選後仍然收埋。重點新聞每條預設只見時間同標題，撳開先見摘要同「新聞來源」（BlockBeats、PANews 一樣），相關 X 連結仍然唔顯示。BigTechAlert 一樣收成一行，仍然獨立一欄。收起一行嘅時間只顯示 月/日 時:分，冇寫 Asia/Shanghai
- 收埋兩段說明字（v0.1.13）：頁頂「情緒只係帖文語氣，唔係倉位，亦唔係買賣建議。」同語氣比例下面「分類規則 rule-v6…」成段都由頁面拎走，唔係收埋喺撳開後面；分類仍然用 rule-v6，冇改
- 讀唔到 data/latest.json → 載入失敗，唔靜默用舊資料

## 暫緩
- 新聞下面「相關 @帳號」X 連結：畫面唔顯示，資料 relatedX 留空

## 已承諾未做
- 圖像化第 2 項（每人語氣細比例條）未做；用戶覺得唔係太重要
- 每 3 小時增量收集（增量狀態 data/incremental-state.json；routine 未開）
- 擴充池再加新／hit KOL 嘅審查流程
- BigTechAlert 補齊近 14 日（暫唔郁）
- 語氣規則仍有可疑：反諷、圖片／影片帖、轉述他人睇法、問句
- 價位抽取：圖入面先有嘅標唔到；跨句「嗰啲位」指代、純即時報價、其他資產價會刻意唔標，可能漏抽
