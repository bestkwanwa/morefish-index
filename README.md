# morefish-index

`morefish.tech` 的配置驱动静态导航页，零外部依赖，构建产物为纯静态 SEO 友好的 `index.html`。

## 文件说明

- `config.json`：站点文案、SEO 描述、鱼缸台词与子域名项目清单（日常更新只改这里）
- `template.html`：静态页面模板（含语义化 HTML、Open Graph / Twitter Card 与 JSON-LD 结构化数据）
- `build.py`：零依赖 Python 3 构建脚本，校验 `config.json` 并生成纯静态 `index.html`
- `index.html`：由 `build.py` 生成的静态产物（线上无运行时 `fetch`，爬虫可直接抓取全部内容）
- `publish.sh`：一键执行构建，并仅将 `index.html` 同步到 VPS

## 配置项目

编辑 `config.json` 中的 `projects` 数组：

```json
{
  "name": "项目名称",
  "url": "https://demo.morefish.tech",
  "host": "可选，自定义右侧显示的域名",
  "desc": "一句话简介",
  "note": "可选备注，例如：自用 · 需登录",
  "hidden": false
}
```

其他常用配置项：
- `site.description`：用于 `<meta name="description">`、OG/Twitter 卡片与 JSON-LD（留空则自动根据公开项目生成）
- `site.links`：页脚外链数组，每项为 `{ "label": "名称", "url": "https://..." }`
- `fish.hint` / `fish.lines`：鱼缸提示语与点击轮播文案

> 说明：发布时不会上传 `config.json`，`"hidden": true` 的项目也不会写入 `index.html`。但如果本仓库设为公开 GitHub 仓库，仍请勿在 `config.json` 中存放密钥或敏感信息。

## 本地构建与预览

修改 `config.json` 后运行：

```bash
python3 build.py
```

生成的 `index.html` 是纯静态文件，可直接双击用浏览器打开，或用本地 HTTP 服务预览：

```bash
python3 -m http.server 8765 --bind 127.0.0.1
```

## 一键构建并发布到 VPS

在本地创建 `.env.local`（已被 `.gitignore` 忽略，不会提交到 GitHub）：

```bash
VPS_TARGET="<vps-user>@<vps-ts-ip>"
REMOTE_DIR="/srv/www/morefish-index"
```

之后每次改完 `config.json` 直接执行：

```bash
./publish.sh
```

脚本会自动先执行 `python3 build.py` 重新生成 `index.html`，再通过单次 SSH 原子写入 VPS（自动建目录并设 `644` 权限，不依赖远端 `rsync`）。临时覆盖目标主机可执行：

```bash
VPS_TARGET=user@100.x.y.z ./publish.sh
```
