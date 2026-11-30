# SIC/XE Assembler

以 Python 實作的簡易 Two-Pass SIC/XE 組譯器，可將 SIC/XE 組合語言原始碼組譯為 Object Program（`H` / `T` / `M` / `E` records），並在終端機輸出 Pass 1 與 Pass 2 的組譯結果。

## 功能特色

- **Two-Pass 組譯流程**
  - **Pass 1**：建立 Symbol Table（`SYMTAB`）、計算位址（`LOCCTR`）與程式長度，並檢查重複符號與保留字錯誤。
  - **Pass 2**：產生各指令的 Object Code，並輸出 `H`、`T`、`M`、`E` records 至 `output.obj`。
- **支援格式與定址模式**
  - 指令格式：Format 2、Format 3、Format 4（`+`）
  - 定址模式：Simple、Immediate（`#`）、Indirect（`@`）、Indexed（`,X`）、PC-relative、Base-relative（自動於位移超出範圍時切換）
- **支援組譯指引（Directives）**
  - `START`、`END`、`BASE`、`BYTE`（`C'...'`、`X'...'`）、`WORD`、`RESW`、`RESB`
- **零外部相依**：僅使用 Python 標準函式庫。

## 專案結構

```text
.
├── assembler.py        # SIC/XE Two-Pass 組譯器主程式
├── benchmark/          # 測試用 SIC/XE 範例與對照輸出
└── README.md
```

## 執行方式

需要 Python 3.8 以上版本：

```bash
python assembler.py
```

執行後依提示輸入組語檔案路徑（例如 `benchmark/code1.asm`）：

```text
Please enter the input file name (e.g., input.asm, input.txt): benchmark/code1.asm
```

程式會在終端機印出：
1. **Pass 1 Results**：程式長度、`SYMTAB`、各行位址
2. **Pass 2 Results**：各行對應的 Object Code

並於當前目錄產生 `output.obj`。

## 目前限制

- `benchmark/code1.asm` 為目前實作支援的標準範例。
- 尚未支援 Literals（如 `=C'EOF'`，見 `code2.asm`）與 Control Sections / `EXTDEF` / `EXTREF`（見 `code3.asm`）。
