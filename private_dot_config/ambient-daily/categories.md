# ambient-daily categories

The categories that every "時間の使い方" session is sorted into.
One line per category, written as `- 名前 · #色 · 定義`.
A name is exactly two Japanese characters; any other name is ignored (and logged), because the note lines could not be read back.
The order here is the order of chart legends, table columns and frontmatter keys.

Changing a name or a definition regenerates the notes of the last seven days the next morning; a color change only redraws the charts.
Older notes keep their old categories until they are regenerated with `--force`; charts still count them, in gray.

## Categories

- 会議 · #e8590c · Meet・Zoom・Teams などの打ち合わせ
- 開発 · #1c7ed6 · コーディング、エージェントの見守り（Orca・cmux・Claude Code）、設計、環境の整備（dotfiles・設定）
- 経営 · #2f9e44 · 会社を回す手続き: 経理・請求・税・銀行・契約。人とのやり取りではなく手続きそのもの
- 連絡 · #f59f00 · 人とのやり取りそのもの: Gmail・Slack・Chatwork での読み書きと返信
- 執筆 · #ae3ec9 · 提案書・議事録・ブログ・Obsidian での文章書き
- 調査 · #0ca678 · 仕事のための調べもの・技術記事・ドキュメント読み
- 制作 · #d6336c · ものづくり: 電子工作・木工・3D・Hacking Papa の試作
- 私用 · #8d6e63 · 買い物・娯楽・私的な手続き
