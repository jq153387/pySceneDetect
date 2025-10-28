# 影片自動生成操作手冊工具

本專案提供一個 Python 腳本 (`index.py`)，能夠自動偵測影片中的場景變化，擷取圖片，並讓使用者彈性地編輯說明後，產生一份包含圖片、自訂標題與說明的 Word (.docx) 操作手冊。

## 需求 (Requirements)

請先確保您已安裝必要的 Python 套件：

```bash
pip install opencv-python pyscenedetect python-docx
```

## 使用教學 (Usage)

本工具採用三步驟流程，讓您對產出的手冊有完全的控制權。

### 第一步：擷取圖片與設定檔

首先，執行 `extract` 模式來處理您的影片。這個步驟會偵測場景、擷取候選圖片（每個場景的開始、中間畫面），並在輸出資料夾中建立一個 `steps.json` 設定檔模板。

**指令範例：**
```bash
# 使用預設的敏感度 (15)
python index.py extract demo.mp4

# 或自訂敏感度 (數值越低越敏感)
python index.py extract demo.mp4 --threshold 10
```

執行後，會在 `output_steps/` 資料夾下建立一個與影片同名的資料夾（例如 `output_steps/demo`），裡面包含了所有擷取的 `.png` 圖片和一個 `steps.json` 檔案。

### 第二步：手動編輯與篩選

這是整個流程中最關鍵的一步，完全由您手動操作：

1.  **篩選圖片**：進入 `output_steps/demo` 資料夾，檢視所有圖片，並**刪除**您覺得不需要的、多餘的或不具代表性的圖片。
2.  **編輯設定檔**：使用任何文字編輯器打開 `steps.json` 檔案。
    *   修改 `main_title` 欄位，這將是您 Word 文件的總標題。
    *   逐一修改 `steps` 列表中的項目，為您保留的每一張圖片填寫客製化的 `title` (步驟標題) 和 `description` (步驟說明)。
    *   如果您在第一點刪除了某張圖片，記得也要把 `steps.json` 中對應的那個步驟項目（`{...}` 區塊）一併刪除。

### 第三步：生成手冊

當您完成圖片篩選和 `steps.json` 的編輯後，執行 `generate` 模式。

**指令範例：**
```bash
python index.py generate output_steps/demo
```

腳本會讀取 `output_steps/demo` 資料夾中您編輯好的 `steps.json` 和篩選後留下的圖片，並在 `output_steps/` 路徑下生成最終的 Word 文件（例如 `demo.docx`）。

## 參數說明 (Parameter Details)

### `extract` 模式
*   `video_path`：(必要) 影片檔案的路徑。
*   `--threshold`：(可選) 場景偵測的敏感度，預設值為 `15`。數值越低，偵測到的場景越多。
*   `--add-step-prefix`：(可選) 在生成 `steps.json` 時，自動在每個步驟的 `title` 欄位前加上 "步驟X:" 的前綴。預設為不加。

### `generate` 模式
*   `image_directory`：(必要) 包含圖片和 `steps.json` 的資料夾路徑。
*   `--output`：(可選) 指定輸出的 Word 檔名。如果省略，檔名會與圖片資料夾的名稱相同。
