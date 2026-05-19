# 我的第一間

把購物網站上的商品價格換算成首購頭期款進度。這不是 ETF 股數換算器，而是一個溫柔的買房進度外掛：使用者按下「先不買」後，外掛只記錄金額與日期，讓小屋進度慢慢成形。

## 功能

- Chrome Manifest V3，零建置、純 HTML/CSS/JS。
- 支援 momo、PChome、蝦皮、Yahoo 購物、博客來。
- 在有效商品價格旁顯示低干擾提醒，例如 `先不買 +0.18%`。
- 點開後可把這筆金額記到小屋進度。
- Popup 可設定城市房型模板、調整頭期款目標、暫停提醒、清空進度。
- 不保存商品名稱、商品連結或購物紀錄。

## 載入測試

1. 開啟 Chrome。
2. 進入 `chrome://extensions`。
3. 開啟「開發人員模式」。
4. 選擇「載入未封裝項目」。
5. 選取 `E:\Codex_project\8_遊戲開發\first-home-progress-extension`。

## 專案結構

- `manifest.json`：Chrome 外掛宣告。
- `content.js` / `content.css`：購物頁價格偵測與提醒 UI。
- `background.js`：Chrome storage 與進度資料管理。
- `popup.html` / `popup.js` / `popup.css`：設定與小屋進度面板。
- `data/housing-templates.js`：城市與房型估算快照。
- `tools/build_housing_snapshot.py`：用實價登錄 CSV 產生模板資料的輔助工具。
- `tests/`：靜態與資料處理測試。

## 測試

```powershell
python -m unittest discover -s .\first-home-progress-extension\tests
```

## 資料來源

第一版內建數字是產品原型用的估算快照，正式發布前應用內政部實價登錄最新批次資料重建。參考：

- https://data.gov.tw/dataset/25119
- https://data.gov.tw/news/1861
- https://lvr.land.moi.gov.tw/R11/jsp/link.jsp
