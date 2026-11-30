# Changelog

Newest first. The top entry is the current version: `tools/build.py` reads
its number, date and `en:` / `zh:` lines into `download/manifest.json`, and
the website shows them as "What's new". Write them for teachers, in plain
words.

## 1.7.5 — 2026-11-30
- en: Chinese wording only: the Chinese setup steps and file notes now read more naturally and use the skill's new Chinese name, DSE 經濟圖繪製. The diagrams are the same; no need to download it again.
- zh: 只更新中文字眼：中文設定步驟及檔案說明改寫得更通順，並採用新中文名稱「DSE 經濟圖繪製」。圖的內容不變，毋須重新下載。

## 1.7.4 — 2026-11-30
- en: New home: the skill now lives with the other DSE Economics skills in one place. Download it again from the same website; the diagrams are the same.
- zh: 新家：本技能已與其他 DSE 經濟技能放在同一處。請在同一網站重新下載；圖的內容不變。

## 1.7.3 — 2026-11-05
- en: Chinese elasticity wording now follows the EDB glossary: 彈性需求, 低彈性需求 (and 高彈性 for a flat curve). Nothing changes in how you use the skill.
- zh: 彈性用詞依教育局詞彙：彈性需求、低彈性需求（平坦的需求曲線稱高彈性）。使用方法不變。

## 1.7.2 — 2026-11-05
- en: More Chinese wording follows the EDB supplement: 界外成本, 界外效益, and 價格水平 in diagram titles. Nothing changes in how you use the skill.
- zh: 更多中文用詞依教育局補充資料：界外成本、界外效益，圖題用「價格水平」。使用方法不變。

## 1.7.1 — 2026-11-04
- en: Chinese diagram wording now follows the EDB supplement: 效率損失, 通脹／通縮差距, 勞力供應／需求, 資本物品, 界外效應. Nothing changes in how you use the skill.
- zh: 圖中文字改依教育局補充資料：效率損失、通脹／通縮差距、勞力供應／需求、資本物品、界外效應。使用方法不變。

## 1.7.0 — 2026-10-28
- en: Nothing changes in how you use the skill. Behind the scenes, every diagram now comes with a short drawing plan, so DSEconMentor's AI tutor can adjust these diagrams for a student's question.
- zh: 使用方法不變。每幅圖現已附簡短的繪圖說明，讓 DSEconMentor 的 AI 導師可按學生的問題調整這些圖。

## 1.6.0 — 2026-10-28
- en: Nothing changes in how you use the skill. Behind the scenes, every diagram now has a Chinese title and a short description, so DSEconMentor's AI tutor can show these same diagrams to students.
- zh: 使用方法不變。每幅圖現已附中文標題及簡短說明，讓 DSEconMentor 的 AI 導師可以向學生展示同一批圖。

## 1.5.2 — 2026-10-03
- en: Grok setup is now one step: upload dse-econ-graph.zip as a skill (Plugins ▸ Skills ▸ Add skill ▸ Upload skill file). No project or instructions text needed.
- zh: Grok 設定只需一步：把 dse-econ-graph.zip 上載為技能（插件 ▸ 技能 ▸ 新增技能 ▸ 上傳技能檔案），不用建立專案或輸入指示文字。

## 1.5.1 — 2026-10-02
- en: ChatGPT now has its own download, dse-econ-graph-chatgpt.zip: upload it with Plugins ▸ Upload plugin (the normal zip was rejected).
- zh: ChatGPT 新增專用下載 dse-econ-graph-chatgpt.zip，在 Plugins ▸ Upload plugin 上載（普通版本會被拒絕）。

## 1.5.0 — 2026-10-02
- en: One download for everything: dse-econ-graph.zip. Upload it to Grok, Claude or ChatGPT (web versions too). Grok is recommended; Claude and ChatGPT need a VPN in Hong Kong.
- zh: 只需下載一個檔案 dse-econ-graph.zip，上載到 Grok、Claude 或 ChatGPT（網頁版亦可）。建議使用 Grok；Claude 和 ChatGPT 在香港需使用 VPN。
- en: Mirrors every supply-and-demand and AD-AS diagram in the marking schemes: 32 new templates (43 in all), each listed with the past-paper questions it matches.
- zh: 涵蓋評卷參考中所有供求圖及 AD-AS 圖：新增 32 個範本（共 43 個），並列出對應的歷屆試題。
- en: Just paste the question and its marking scheme: the AI replies with the finished diagram only, in the question's language.
- zh: 只需貼上題目和評卷參考：AI 直接回覆畫好的圖，語言跟題目一樣。
- en: Made for Grok: set it up once in a Grok Project and every chat there can draw diagrams.
- zh: 為 Grok 而設：在 Grok 專案設定一次，之後每個對話都能畫圖。
- en: If the AI cannot draw Chinese text, it shows the English diagram and gives a one-paste Colab version for 中文.
- zh: 如 AI 未能顯示中文字，會先給英文圖，並提供可在 Colab 一按即畫的中文版。

## 1.4.1 — 2026-10-02
- en: Total-revenue diagrams show only the change in TR. New template: demand increase → increase in TR.
- zh: 總收入圖只顯示總收入的變化。新範本：需求增加 → 總收入增加。

## 1.4.0 — 2026-10-02
- en: The AI shows the picture directly in the chat.
- zh: AI 直接在對話中顯示圖片。

## 1.3.0 — 2026-10-02
- en: Start page for teachers; automatic label tidy.
- zh: 老師使用說明；標籤自動排位。

## 1.2.0 — 2026-10-02
- en: Made for Gemini.
- zh: 為 Gemini 而設。

## 1.1.0 — 2026-10-02
- en: Usable without coding.
- zh: 不需識寫程式。

## 1.0.0 — 2026-10-02
- en: First release: the skill, the dsegraph library and 10 English / Chinese templates.
- zh: 首個版本：技能檔、dsegraph 程式庫及 10 個中英文範本。
