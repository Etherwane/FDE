# W2 Git 实操练习手册

> 目标：掌握 FDE 日常必用的 Git 流程 —— commit / branch / merge / PR。
> 本机 Git 2.55.0 已可用，下面命令可直接照着敲。

---

## 为什么要练 Git

FDE 在客户现场改代码，最容易出的事故是：
"我改了一版，客户说不好，想退回昨天那版——但已经覆盖掉了。"

Git 就是你的**时光机 + 多人协作协议**。不会 Git 的 FDE，在客户现场等于裸奔。

---

## 练习 1：初始化仓库 + 第一次提交（必做）

```bash
# 进入 W2 目录
cd D:/program/workbuddy/日常/FDE转型/W2

# 初始化仓库
git init

# 查看状态（会看到一堆未跟踪文件）
git status

# 配置身份（只在本仓库生效）
git config user.name "你的名字"
git config user.email "你的邮箱@example.com"

# 暂存指定文件
git add README.md app/main.py

# 提交（必须写清楚做了什么）
git commit -m "feat: 初始化订单查询 API 服务"

# 查看提交历史
git log --oneline
```

**要点**：
- `git add` 是"放入待提交区"，`git commit` 才是"真正存档"；
- commit message 用 `feat:` / `fix:` / `docs:` 前缀，是行业规范，客户团队都这么写。

---

## 练习 2：分支操作（必做）

```bash
# 新建一个分支：添加健康检查接口
git checkout -b feature/health-check

# 修改文件后提交（这里先做个演示提交）
git add .
git commit -m "feat: 添加健康检查接口"

# 切回主分支
git checkout master

# 合并 feature 分支
git merge feature/health-check

# 删除已合并的分支
git branch -d feature/health-check

# 查看分支列表
git branch
```

**要点**：永远不要在 master 上直接改功能——客户现场随时可能要回滚，分支就是你的安全网。

---

## 练习 3：模拟冲突与解决（进阶）

```bash
# 两人同时改一个文件才会冲突，这里模拟一遍：
git checkout -b feature/A
# 修改 api_std.py 里某行，提交
git checkout master
git checkout -b feature/B
# 修改同一行成不同内容，提交
git checkout master
git merge feature/A
git merge feature/B   # 此时会报 CONFLICT
```

冲突时打开文件会看到：
```
<<<<<<< HEAD
（当前分支的内容）
=======
（要合并进来的内容）
>>>>>>> feature/B
```
手动改成正确内容后：
```bash
git add api_std.py
git commit -m "fix: 解决合并冲突"
```

---

## 练习 4：连接远程仓库 + PR（了解流程）

```bash
# 在 GitHub/Gitee 上先创建一个空仓库，拿到地址后：
git remote add origin https://github.com/你的用户名/fde-w2.git

# 推送到远程
git push -u origin master

# 在网页上创建 Pull Request（或 Merge Request）
# 流程：feature 分支 → 发起 PR → 同事 review → 合并
```

**FDE 现场话术**："我把改动提了个 PR，你 review 一下再合并"——
这句话背后是整套协作规范，客户团队一听就知道你专业。

---

## 常用命令速查表

| 场景 | 命令 |
|---|---|
| 看改了什么 | `git diff` |
| 看提交历史 | `git log --oneline --graph` |
| 撤销未提交的修改 | `git checkout -- <file>` |
| 回退到上个提交 | `git reset --hard HEAD~1`（危险，确认后再用） |
| 临时保存现场 | `git stash` / `git stash pop` |
| 看某行是谁改的 | `git blame <file>` |

---

## 本周验收

- [ ] 能独立 init 仓库并完成一次 commit
- [ ] 能创建/切换/合并/删除分支
- [ ] 能解释为什么不要在 master 上直接改功能
- [ ] W2 目录已 push 到 GitHub（可选，需你有账号）

---

## ✅ 本次已实操记录（2026-12-10）

已在本目录真实走完一遍，当前仓库状态：

```
$ git log --oneline --graph
* df0d85d docs: 添加 curl 手动测试命令
* 443429b feat: W2 API+Git+Docker 项目初始化
```

走过的完整流程：
1. `git init` 初始化仓库
2. `git config user.name/email` 配置身份
3. `git add` + `git commit -m "feat: ..."` 首次提交（10 个文件）
4. `git checkout -b feature/add-curl-test` 建分支
5. 在分支上新增 `app/curl测试命令.md` 并提交
6. `git checkout master` 切回主分支
7. `git merge feature/add-curl-test` 合并
8. `git branch -d feature/add-curl-test` 删除已合并分支

**当前 master 分支有 2 个提交，工作区干净。**
下一步（等你准备好）：在 GitHub 建空仓库 → `git remote add origin ...` → `git push -u origin master`。
