# 🚀 快速推送到GitHub

## 一键推送命令

打开命令行（PowerShell或CMD），执行以下命令：

```bash
# 进入项目目录
cd D:\Project_3\drawing

# 添加所有更改
git add .

# 提交更改（使用简短描述）
git commit -m "v3.0: 新增撤销、复制、对齐等特色功能"

# 推送到GitHub
git push origin main
```

## 如果是第一次推送

```bash
# 初始化Git（如果还没有初始化）
git init

# 添加远程仓库（替换成你的GitHub仓库地址）
git remote add origin https://github.com/your-username/your-repo.git

# 添加所有文件
git add .

# 提交
git commit -m "v3.0: 初始提交"

# 推送并设置上游分支
git push -u origin main
```

## 验证推送成功

1. 打开浏览器访问你的GitHub仓库
2. 刷新页面
3. 查看是否有最新的提交记录
4. 点击README.md查看是否更新

## 遇到问题？

### 问题：推送被拒绝
**解决**：先拉取远程更改
```bash
git pull origin main --rebase
git push origin main
```

### 问题：文件太大
**解决**：检查是否有大文件没有被.gitignore忽略
```bash
git status
```

### 问题：需要登录GitHub
**解决**：使用Personal Access Token
1. GitHub → Settings → Developer settings → Personal access tokens
2. 生成新token
3. 推送时使用token作为密码

## 推荐提交信息格式

```bash
# 新功能
git commit -m "✨ feat: 添加撤销功能"

# 修复bug
git commit -m "🐛 fix: 修复贝塞尔曲线崩溃"

# 更新文档
git commit -m "📝 docs: 更新README到v3.0"

# 版本发布
git commit -m "🎨 v3.0: 特色功能大更新"
```

---

**就是这么简单！** ✅

详细说明请查看 [GIT_PUSH_GUIDE.md](GIT_PUSH_GUIDE.md)

