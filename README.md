# myM3U

自动将两个北京联通 IPTV 播放列表合并为新的 M3U，适配本地 `rtp2httpd` 拉取使用。

## 频道与 EPG 来源

| 用途 | 仓库 / 作者 | 链接 |
| --- | --- | --- |
| **频道顺序来源 (A)** | [qwerttvv/Beijing-IPTV](https://github.com/qwerttvv/Beijing-IPTV) | `https://raw.githubusercontent.com/qwerttvv/Beijing-IPTV/master/IPTV-Unicom.m3u` |
| **EPG 元数据、台标与组播地址来源 (B)** | [zzzz0317/beijing-unicom-iptv-playlist](https://github.com/zzzz0317/beijing-unicom-iptv-playlist) | `https://raw.githubusercontent.com/zzzz0317/beijing-unicom-iptv-playlist/refs/heads/main/iptv-multicast.m3u` |
| **EPG 节目单** | [zzzz0317/beijing-unicom-iptv-playlist](https://github.com/zzzz0317/beijing-unicom-iptv-playlist) | `https://raw.githubusercontent.com/zzzz0317/beijing-unicom-iptv-playlist/refs/heads/main/epg.xml.gz` |

> 感谢以上开源项目作者的维护与分享，本项目仅用于个人整理与自动同步。

## 合并规则

1. 严格按照 **A** 的频道顺序排列（自动跳过被 `#` 注释掉的频道），并重新生成连续的 `channel-number`。
2. 通过组播地址 `IP:port`（如 `239.3.1.129:8008`）匹配 **B** 中的频道，复用 **B** 的 `tvg-id`、`tvg-name`、`tvg-logo`、`group-title` 和 `rtp://IP:port` 地址，以便完美匹配 **B** 的 EPG 和供 `rtp2httpd` 直接拉取。
3. **A** 中有但 **B** 中未匹配到的频道会保留在原位置，并将播放地址转换为 `rtp://IP:port`。
4. 生成的 `playlist.m3u` 文件头保留 **B** 的 `x-tvg-url`，播放器会自动拉取配套 EPG。

## 部署到 GitHub

1. 在 GitHub 新建一个仓库（例如 `myM3U`），将本项目推送上去：
   ```bash
   git init
   git add .
   git commit -m "init"
   git branch -M main
   git remote add origin https://github.com/<你的用户名>/myM3U.git
   git push -u origin main
   ```
2. 进入仓库 **Settings → Actions → General → Workflow permissions**，选择 **Read and write permissions** 并保存。
3. 在 **Actions** 页面手动运行一次 **Update IPTV M3U**，此后每天北京时间 **04:00** 会自动检查并更新 `playlist.m3u`。
4. 在本地 `rtp2httpd` 中使用生成的 raw 链接拉取：
   ```
   https://raw.githubusercontent.com/<你的用户名>/myM3U/main/playlist.m3u
   ```

## 文件说明

- `merge_m3u.py`：合并脚本（仅依赖 Python 标准库，无第三方包）。
- `.github/workflows/update.yml`：GitHub Actions 定时更新工作流。
- `playlist.m3u`：自动生成的最终播放列表（首次运行 Actions 后生成）。
