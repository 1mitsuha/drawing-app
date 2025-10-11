# GitHub 推送指南

## 📤 将最新代码推送到GitHub

### 方法1：使用命令行（推荐）

#### 步骤1：检查Git状态
```bash
cd D:\Project_3\drawing
git status
```

#### 步骤2：添加所有更改
```bash
# 添加所有文件
git add .

# 或者选择性添加
git add README.md
git add core/
git add gui/
git add *.py
```

#### 步骤3：提交更改
```bash
git commit -m "🎨 v3.0: 新增撤销、复制、对齐等特色功能"
```

或者使用更详细的提交信息：

```bash
git commit -m "🎨 v3.0 重大更新

新增功能:
- ✨ 撤销功能 (Ctrl+Z)
- ✨ 快速复制 (Ctrl+D)
- ✨ 图形对齐工具 (6种方式)
- ✨ 吸附到网格
- ✨ 位置锁定
- ✨ 导出选区为PNG
- ✨ 贝塞尔曲线 (Windows风格)
- ✨ 5种新图形
- ✨ 文本工具和画笔效果
- ✨ 画布缩放和平移

优化:
- 🔧 UI布局可调整
- 🔧 图层锁定真正生效
- 🔧 选择框对齐优化

修复:
- 🐛 贝塞尔曲线选择崩溃
- 🐛 拖动速度不一致
"
```

#### 步骤4：推送到GitHub
```bash
# 推送到主分支
git push origin main

# 或者推送到master分支（取决于你的仓库配置）
git push origin master

# 如果是第一次推送，需要设置上游分支
git push -u origin main
```

### 方法2：使用Git图形界面工具

#### 选项A：GitHub Desktop
1. 打开GitHub Desktop
2. 选择你的仓库
3. 查看更改的文件列表
4. 填写提交信息："v3.0: 新增撤销、复制、对齐等特色功能"
5. 点击 "Commit to main"
6. 点击 "Push origin"

#### 选项B：VS Code
1. 打开VS Code
2. 点击左侧"源代码管理"图标
3. 查看更改文件
4. 点击 "+" 暂存所有更改
5. 输入提交信息
6. 点击 "✓ 提交"
7. 点击 "..." → "推送"

## 🔍 推送前检查清单

### 必须检查的文件

- [ ] `README.md` - 已更新到最新功能
- [ ] `requirements.txt` - 包含所有依赖
- [ ] `.gitignore` - 确保不提交不必要的文件

### 建议添加的文件

```bash
# .gitignore 内容
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
*.so
*.egg
*.egg-info/
dist/
build/
.vscode/
.idea/
*.swp
*.swo
*~
.DS_Store
```

### 不应该推送的内容

- ❌ `__pycache__` 目录
- ❌ `.pyc` 编译文件
- ❌ `dist/` 和 `build/` 目录
- ❌ 个人配置文件
- ❌ 测试用的临时文件

## 📋 完整推送流程

```bash
# 1. 进入项目目录
cd D:\Project_3\drawing

# 2. 查看当前状态
git status

# 3. 查看分支
git branch

# 4. 如果有未跟踪的文件，创建.gitignore
echo "__pycache__/" >> .gitignore
echo "*.pyc" >> .gitignore
echo ".vscode/" >> .gitignore

# 5. 添加所有更改
git add .

# 6. 提交更改
git commit -m "🎨 v3.0: 新增多个特色功能，优化UI和修复bug"

# 7. 推送到远程仓库
git push origin main

# 8. 查看推送结果
git log --oneline -5
```

## 🏷️ 创建版本标签（可选）

为重要版本创建标签：

```bash
# 创建标签
git tag -a v3.0 -m "版本3.0 - 特色功能大更新"

# 推送标签
git push origin v3.0

# 或者推送所有标签
git push origin --tags
```

## 🔧 常见问题解决

### 问题1：推送被拒绝

```bash
# 错误信息：! [rejected] main -> main (fetch first)

# 解决方法1：先拉取再推送
git pull origin main --rebase
git push origin main

# 解决方法2：强制推送（谨慎使用）
git push origin main --force
```

### 问题2：文件过大

```bash
# 如果有大文件导致推送失败

# 查看大文件
git rev-list --objects --all | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' | sed -n 's/^blob //p' | sort --numeric-sort --key=2 | tail -n 10

# 从历史中删除大文件
git filter-branch --tree-filter 'rm -f path/to/large/file' HEAD
```

### 问题3：需要同步远程更改

```bash
# 拉取最新代码
git pull origin main

# 解决冲突后
git add .
git commit -m "解决冲突"
git push origin main
```

## 📊 验证推送成功

1. **访问GitHub仓库页面**
   - 刷新页面
   - 检查最新提交时间
   - 查看提交信息

2. **检查文件更新**
   - README.md 是否更新
   - 代码文件是否最新
   - 提交数量是否增加

3. **查看提交历史**
   ```bash
   git log --graph --oneline --all
   ```

## 🎯 推送后的建议

### 创建Release（发布版本）

1. 访问GitHub仓库
2. 点击 "Releases" → "Create a new release"
3. 填写信息：
   - Tag: `v3.0`
   - Title: `v3.0 - 特色功能大更新`
   - Description: 复制README中的更新日志
4. 点击 "Publish release"

### 更新仓库描述

在GitHub仓库页面：
1. 点击 "About" 旁的设置图标
2. 填写：
   - Description: "专业绘图系统 - 基于PyQt6的功能丰富的绘图应用"
   - Website: (如果有)
   - Topics: `python`, `pyqt6`, `drawing`, `graphics`, `gui`

## 📝 提交信息规范

使用约定式提交（Conventional Commits）：

```
<类型>: <描述>

[可选的正文]

[可选的脚注]
```

**类型：**
- `✨ feat`: 新功能
- `🐛 fix`: 修复bug
- `📝 docs`: 文档更新
- `💄 style`: 代码格式调整
- `♻️ refactor`: 重构
- `⚡️ perf`: 性能优化
- `✅ test`: 测试相关
- `🔧 chore`: 构建/工具相关

**示例：**
```bash
git commit -m "✨ feat: 添加撤销功能"
git commit -m "🐛 fix: 修复贝塞尔曲线选择崩溃"
git commit -m "📝 docs: 更新README到v3.0"
```

## 🔗 相关命令

```bash
# 查看远程仓库信息
git remote -v

# 查看提交历史
git log --oneline

# 查看文件差异
git diff

# 撤销未提交的更改
git checkout -- <file>

# 撤销已暂存的更改
git reset HEAD <file>

# 修改最后一次提交
git commit --amend
```

---

**祝推送顺利！** 🚀

如有问题，请查看 [Git官方文档](https://git-scm.com/doc)

