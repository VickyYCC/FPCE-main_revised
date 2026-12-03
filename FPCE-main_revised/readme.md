# 專案來源與修改說明

本專案程式碼是基於論文FPCE的官方開源實作進行修改：  
https://github.com/ahsanur-research/FPCE。


## 論文引用

Rahman, A., Roy, K., Maliha, R., & Chowdhury, T. F. (2024, August). A fast exact algorithm to enumerate maximal pseudo-cliques in large sparse graphs. In Proceedings of the 30th ACM SIGKDD Conference on Knowledge Discovery and Data Mining (pp. 2479-2490).

## 主要修改內容

- data資料夾存放資料集
- 新增C程式：`fpce_candidate.c`（依據原始程式碼`fpce.c`修改）
- 新增Python程式：`export_fpce_excel_stdlib.py`
- `results`資料夾存放使用原版與自行改良版FPCE執行所得的實驗結果。

# 實驗環境

- 作業系統：Linux

# 資料集來源

## BioGRID—生物蛋白質互動網路

頂點代表蛋白質，邊代表蛋白質之間的交互作用。  
可以找到可能具有密切關聯的蛋白質群組。

- 頂點數：9,436
- 邊數：31,182
- 圖類型：無向圖
- 來源：論文Github的檔案附的

## com-amazon—Amazon商品共同購買網路

頂點代表Amazon商品，邊代表兩項商品之間經常被客戶一起購買的關係。  
可以用於研究商品關聯。

- 頂點數：334,863
- 邊數：925,872
- 圖類型：無向圖
- 來源：https://networkrepository.com/com-amazon.php（資料集放在data資料夾）

# 如何運行程式碼

## 步驟

### 安裝Ubuntu虛擬機

1. 用系統管理員身分開啟Windows PowerShell執行指令：
   ```bash
   wsl --install -d Ubuntu
   ```
2. 重新啟動電腦
3. 設定Linux帳號密碼

### 將Windows的檔案放進Ubuntu

1. 打開檔案總管
2. 點開左側導覽列的最下方Linux（企鵝圖示）進入Ubuntu。
3. 進入路徑：home → 你的Ubuntu使用者名稱
4. 把檔案下載解壓縮後拖曳進資料夾裡

### 執行程式

1. 用系統管理員身分開啟WSL
2. 進入專案資料夾並設定執行權限：
   ```bash
   cd ~/FPCE-main_revised
   chmod +x code/FPCE/fpce code/FPCE/fpce_candidate
   ```
3. 測試BioGRID資料集輸入：
   ```bash
   python3 export_fpce_excel_stdlib.py --graph biogrid.grh --min-size 10 --density 0.9 --runs 50 --output FPCE_BioGRID_results.xlsx
   ```
   輸出`FPCE_BioGRID_results.xlsx`查看結果。

   測試com-amazon資料集輸入：
   ```bash
   python3 export_fpce_excel_stdlib.py --graph data/com-amazon.grh --min-size 5 --density 0.8 --runs 5 --output FPCE_Amazon_results.xlsx
   ```
   輸出`FPCE_Amazon_results.xlsx`查看結果。

   可以自行更改設定的數值：`min-size`代表最小頂點數；`density`代表最小密度；`runs`代表要重複執行幾次。

## 原作者與著作權聲明

本專案延伸自 [Rahman 等人的 FPCE 官方開源實作](https://github.com/ahsanur-research/FPCE)，論文引用已保留於上方「論文引用」章節。原始 C 程式包含 Takeaki Uno 的 PCE 作者資訊，以及學術使用、修改與再散布聲明。改良版 `fpce_candidate.c` 保留了原始 `fpce.c` 的作者資訊與相關聲明。公開使用與再散布時，仍應遵守原始碼與資料集的適用條件。

原作者網站：[http://research.nii.ac.jp/~uno/index.html](http://research.nii.ac.jp/~uno/index.html)
