# NBIOT_RPI3 — Raspberry Pi 3 Remote UART Test for SIM7080 (NB-IoT/LTE-M)

## 1. 專案目的（Why）
這個專案用 **Raspberry Pi 3 (RPI3)** 遠端控制一個 **UART 裝置：SIM7080 NB-IoT/LTE-M 模組**，目標是在 **澳洲 (Australia)** 做網路連線與 AT Command 驗證。

用途很務實：
- 在出 MCU 版本前，先用 RPI3 把 **AT command 流程跑通**、把 **回應行為錄下來**。
- 建立一套可重複、可比對的測試流程，未來 MCU 只要「照表操課」比對結果即可。

> 核心精神：**RPI3 當成 AT 測試治具 + log 伺服器**  
> 你的 MCU 未來只是在模仿 RPI3 的指令序列與時序。

---

## 2. 專案範圍（Scope）
本 repo 包含：
- RPI3 端 UART 連線設定與測試方法
- SIM7080 的基本 bring-up、網路註冊、PDP/PS attach、Socket/HTTP/MQTT 測試腳本（可逐步擴充）
- 測試 log 的保存、比對與回歸流程（Regression-friendly）

不包含（先不要急著加戲）：
- 自動化 CI（除非你確定你有「可遠端開關電源」與「可重置模組」的硬體）
- 大量客製化功能（先把 AT command 行為穩穩抓住）

---

## 3. 目標環境（Target Environment）
- Location: Australia
- Radio: SIM7080 (NB-IoT / LTE-M)
- Host: Raspberry Pi 3 + Raspberry Pi OS (Debian-based)
- Connection: UART (3.3V logic)

---

## 4. 硬體需求（Hardware）
### 必要
- Raspberry Pi 3 + microSD
- SIM7080 module（含天線）
- 穩定電源供應（重點！）
  - SIM7080 在發射瞬間會有明顯電流脈衝需求  
  - **供電不穩 = 你會以為是 AT command 不對，其實是電壓掉了**

### 強烈建議
- USB-TTL（備援用，當你懷疑 RPI3 UART 有問題時可以快速交叉驗證）
- 量測工具：萬用表 / 示波器（至少要能看供電掉壓）
- 如果你的模組 UART 是 1.8V：必須有 level shifter（先確認！）

---

## 5. 連線與接線（Wiring）
RPI3 的 UART0（推薦）：
- GPIO14 = TXD0
- GPIO15 = RXD0
- GND 必須共地

典型接法：
- RPI3 TXD0 (GPIO14) → SIM7080 RXD
- RPI3 RXD0 (GPIO15) ← SIM7080 TXD
- RPI3 GND → SIM7080 GND

注意事項（這段很重要）：
- **RPI3 是 3.3V UART**，請確認 SIM7080 UART 電平。  
- 若 SIM7080 模組需要 PWRKEY/RESET/EN 腳位控制：
  - 建議把 PWRKEY / RESET 接到 RPI3 GPIO（後續可以做自動化 reset / power cycle）
  - 但一開始你也可以先用手動按鍵，把流程跑通再說

---

## 6. RPI3 系統設定（Enable UART）
### 6.1 啟用 UART、關閉 serial console 佔用
在 RPI3 上執行：
- `sudo raspi-config`
  - Interface Options → Serial Port
    - Login shell over serial: **No**
    - Serial port hardware: **Yes**

然後檢查裝置節點（常見）：
- `/dev/serial0`（推薦用這個，會自動指向正確 UART）
- 或 `/dev/ttyAMA0`（取決於你系統配置）

重開機：
- `sudo reboot`

### 6.2 快速確認 UART 是否存在
- `ls -l /dev/serial0`
- `dmesg | grep -i tty`

---

## 7. 快速互動測試（Manual Bring-up）
### 7.1 安裝工具
- `sudo apt-get update`
- `sudo apt-get install -y minicom screen`

### 7.2 用 screen 測試（最快）
假設 baudrate = 115200：
- `screen /dev/serial0 115200`

送幾個最基本指令：
- `AT`
- `ATE0`（關 echo，讓 log 乾淨）
- `ATI`（確認模組資訊）
- `AT+CPIN?`（SIM 卡狀態）
- `AT+CSQ`（訊號）
- `AT+CEREG?`（EPS 註冊狀態 / NB-IoT 常看這個）

離開 screen：
- `Ctrl-A` 然後 `K`，再按 `y`

> 如果你打 `AT` 沒反應：  
> 先不要怪 AT 指令。先懷疑：TX/RX 接反？共地沒接？baudrate 不對？模組其實沒開機？供電掉壓？

---

## 8. 自動化測試（Automation Plan）
### 建議資料夾結構
```
> NBIOT_RPI3/
> readme.md
> scripts/
> at_runner.py
> cases/
> 00_basic.json
> 10_network_attach.json
> 20_pdp.json
> 30_socket_tcp.json
> 40_http.json
> 50_mqtt.json
> logs/
> raw/
> parsed/
> docs/
> sim7080_notes.md
> australia_carrier_notes.md
```

### 核心想法
- `cases/*.json`：描述「要送哪些 AT 指令、等待多久、判斷成功條件」
- `at_runner.py`：跑測試、把 UART raw log 存檔、標時間戳
- `logs/`：保留每次測試輸出，未來 MCU 版本可以拿來比對（回歸測試）

---

## 9. 澳洲測試重點（Australia Focus）
你在澳洲測 SIM7080，至少要記錄這些：
- 使用的 SIM 卡電信商/方案（很多 IoT SIM 對 NB-IoT/LTE-M 有限制）
- APN（PDP context 會用到）
- NB-IoT / LTE-M 模式選擇與實際註冊結果
- 註冊時間（cold boot 到 attach 可能很久，尤其 NB-IoT）
- 若失敗：錯誤碼、重試策略、不同位置是否差異（室內外、天線、訊號）

> 你要的是「指令是否正確」；但網路面常常是「指令正確也不一定會成功」。  
> 所以 log 裡面要把 **CME/CMS error**、註冊狀態、訊號值一起存，才有辦法分辨是你錯，還是電信商在搞你。

---

## 10. Log 規格（Log is King）
建議每次測試輸出都包含：
- UTC timestamp / local timestamp
- 指令送出時間
- UART raw response（包含 URC）
- 每個 case 的 pass/fail 與原因

URC（非同步回報）很容易害你判斷錯誤，所以 log 需要「完整保留」。

---

## 11. 安全與穩定性注意事項
- SIM7080 發射瞬間電流需求高：電源設計不穩會 reset、掉線、回應亂掉
- 天線必接、且避免在沒天線狀態下長時間發射（可能傷 RF 前端）
- UART 走線與接地要乾淨，避免長線干擾造成亂碼
- 遠端測試建議要有：
  - 遠端 ssh
  - 遠端可重啟 RPI3
  - 最好還有「遠端可斷電重上電 SIM7080」（繼電器或可控電源）

---

## 12. 下一步（Next Steps）
1. 先用 `screen` / `minicom` 確認 `AT` 可以穩定回應（連續 50 次都 OK）
2. 確認 `ATE0` 後 log 可讀、沒有奇怪亂碼
3. 建立 `00_basic.json` 測試集：`AT / ATI / CPIN / CSQ / CEREG`
4. 再往 `network attach + PDP` 推進（先把「註冊成功」與「PDP 成功」拆開測）
5. 最後再測 Socket/HTTP/MQTT（不要一開始就把所有東西混在一起）

---

## 13. 參考資料
- SIM7080 Series AT Command Manual（請放在本 repo docs 或提供連結）
- Raspberry Pi UART 官方文件（依你使用的 OS 版本調整）