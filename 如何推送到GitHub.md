# 如何推送到 GitHub

項目已經整理完成並提交到本地 Git！現在需要推送到 GitHub。

## 🔐 方法 1：使用 GitHub CLI（推薦）

### 安裝 GitHub CLI
```bash
brew install gh
```

### 登錄並推送
```bash
# 登錄 GitHub
gh auth login

# 推送到遠程倉庫
git push -u origin master
```

---

## 🔑 方法 2：使用 Personal Access Token

### 1. 創建 Token
1. 訪問 https://github.com/settings/tokens
2. 點擊 **Generate new token (classic)**
3. 勾選 **repo** 權限
4. 生成並複製 Token

### 2. 推送時使用 Token
```bash
# 推送（會提示輸入用戶名和密碼）
git push -u origin master

# 輸入：
# Username: weykon
# Password: <粘貼你的 Token>
```

---

## 🔐 方法 3：使用 SSH Key

### 1. 生成 SSH Key
```bash
ssh-keygen -t ed25519 -C "your_email@example.com"
```

### 2. 添加到 GitHub
```bash
# 複製公鑰
cat ~/.ssh/id_ed25519.pub

# 訪問 https://github.com/settings/keys
# 點擊 "New SSH key"，粘貼公鑰
```

### 3. 更改遠程 URL 並推送
```bash
git remote set-url origin git@github.com:weykon/replace-mac-tts.git
git push -u origin master
```

---

## 📊 當前狀態

```bash
✅ 項目已整理完成
✅ 所有更改已提交到本地 Git
✅ 遠程倉庫已配置：https://github.com/weykon/replace-mac-tts.git
⏳ 等待推送到 GitHub
```

## 🎯 推薦：使用 GitHub CLI

最簡單的方法：
```bash
brew install gh
gh auth login
git push -u origin master
```

完成後，你的項目就會出現在 https://github.com/weykon/replace-mac-tts ！
