# SmartDNS 部署与域名分流

本仓库的规则用来选择**由哪组 DNS 服务器回答查询**。例如，让普通国外域名交给 `gb_dns`，让 ChatGPT 和 Netflix 分别交给 `ai_dns` 和 `media_dns`。应用建立连接时使用的出口由路由或代理配置决定。

| 你的环境 | 从这里开始 |
| :--- | :--- |
| 已在 Linux 或 OpenWrt 上运行 SmartDNS | [给现有配置添加规则](#给现有配置添加规则) |
| 准备用 Docker 在 VPS 或路由器上部署 | [用 Docker Compose 部署](#用-docker-compose-部署) |
| 已经启动，想确认查询去了哪里 | [验证分流](#验证分流) |
| 要让系统、路由器或代理软件使用 SmartDNS | [接入设备和应用](#接入设备和应用) |

[完整规则索引](https://github.com/jklolixxs/SmartDNS_Rule/tree/release-rules) · [更新与回退](#更新与回退) · [常见问题](#常见问题) · [旧版教程备份](README.backup.md)

## 给现有配置添加规则

### 选择要分流的域名

从 [下载索引](https://github.com/jklolixxs/SmartDNS_Rule/tree/release-rules) 选择一个来源，点击表格中的条数即可下载。示例使用 `v2fly`，也可以把下载地址中的来源换成 `blackmatrix7` 或 `Loyalsoldier`，注意大小写。各来源提供的分项略有不同。

| 想让哪些域名走同一组 DNS | 选择的文件 |
| :--- | :--- |
| 国内、国外域名分别解析 | `china-list.conf`、`global-list.conf` |
| 所选来源的全部 AI 规则 | `ai-list.conf` |
| 所选来源的全部流媒体规则 | `media-list.conf` |
| 仅 OpenAI 或 Claude | `ai/openai-list.conf` 或 `ai/claude-list.conf` |
| 仅 Netflix 或 Disney+ | `media/netflix-list.conf` 或 `media/disney-list.conf` |

只想为某个平台指定 DNS 时，直接选该平台的分项即可。汇总文件可能包含登录、支付和 CDN 等多个平台共用的域名。

### 下载规则

用有目录写入权限的账户执行以下命令。原生安装默认写入 `/etc/smartdns/rules`。使用下文 Docker 模板时，把第一行改成 `dir=/opt/smartdns/rules`，配置文件里仍用容器路径 `/etc/smartdns/rules`。

```sh
dir=/etc/smartdns/rules
base=https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly
(
  set -e
  mkdir -p "$dir"
  tmp=$(mktemp -d "$dir/.download.XXXXXX")
  trap 'rm -f "$tmp"/*.conf && rmdir "$tmp"' EXIT
  for file in ai-list.conf media-list.conf; do
    curl -fsSL --retry 3 "$base/$file" -o "$tmp/$file"
    test -s "$tmp/$file"
  done
  mv "$tmp"/*.conf "$dir/"
)
```

### 指定 DNS 组

把以下内容追加到 `smartdns.conf`。如果已有国内、国外规则，将新配置放在它们后面。示例用两个公共 DNS 演示分组，实际使用时换成你能访问的上游。已有合适的组时，直接在 `nameserver` 行末填入已有组名，省略两行 `server`。保留至少一个默认上游，用来处理其他查询。

```conf
server 1.0.0.1 -group ai_dns -exclude-default-group
server 8.8.4.4 -group media_dns -exclude-default-group

domain-set -name ai -type list -file /etc/smartdns/rules/ai-list.conf
nameserver /domain-set:ai/ai_dns

domain-set -name media -type list -file /etc/smartdns/rules/media-list.conf
nameserver /domain-set:media/media_dns
```

- `domain-set` 给本地文件命名，`nameserver` 将这个集合指向 DNS 组。`-exclude-default-group` 让专用上游只参与指定给它的查询。
- 同一域名出现在多份列表时，后加载的同类规则会覆盖前面的配置。更具体的子域名规则优先。按「国内和国外 → AI 和流媒体 → 单个平台」的顺序加载，便于设置例外。
- 列表中的 `example.com` 匹配自身及子域名，`-.example.com` 只匹配自身。保留文件中的 `-.` 前缀。转换时会跳过关键词、正则、IP 和进程规则。

**只给 Netflix 指定流媒体 DNS** 时，下载 [Netflix 分项](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly/media/netflix-list.conf)，保存为规则目录下的 `netflix-list.conf`。将上面的两行流媒体规则替换为以下配置，并保留 `media_dns` 上游。

```conf
domain-set -name netflix -type list -file /etc/smartdns/rules/netflix-list.conf
nameserver /domain-set:netflix/media_dns
```

保存后重启 SmartDNS，再[验证分流](#验证分流)。Linux 使用 `systemctl restart smartdns`，OpenWrt 使用 `/etc/init.d/smartdns restart`。由 LuCI 管理配置时，把规则写入 SmartDNS 的自定义配置并保存应用。

## 用 Docker Compose 部署

### 选择模板

以下命令适用于安装了 Docker Engine、Docker Compose 插件和 curl 的 Linux 主机，需有 Docker 和 `/opt` 目录的操作权限。先运行 `docker compose version` 确认 Compose 可用。[Debian 安装 Docker](https://docs.docker.com/engine/install/debian/)

| 模板 | 适用场景 | 启动前需要准备 |
| :--- | :--- | :--- |
| [server](server/smartdns.conf) | VPS 或本机统一解析 | 默认使用公共 DNS，可按需增加分流 |
| [client](client/smartdns.conf) | 国内、国外分别选择上游 | 下载国内和国外列表，确保能直连配置的 DoT 上游 |
| [client-proxy](client-proxy/smartdns.conf) | 让国外组的 DNS 查询经过 SOCKS5 | 下载同样的两个列表，填写容器可访问的代理地址 |

### 首次安装

下面以 `client` 为例。要使用其他模板，修改第一行。配置和规则存放在 `/opt/smartdns/`，Compose 文件单独放在 `/opt/smartdns.yml`。已有配置的用户可直接[添加规则](#给现有配置添加规则)。

```sh
mode=client
(
  set -e
  mkdir -p /opt
  cd /opt
  if [ -e smartdns/smartdns.conf ] || [ -e smartdns.yml ]; then
    echo '已存在 SmartDNS 配置，请先检查 /opt/smartdns/ 和 /opt/smartdns.yml' >&2
    exit 1
  fi
  src=https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule
  mkdir -p smartdns/log smartdns/audit smartdns/cache smartdns/rules
  if [ "$mode" != server ]; then
    for file in china-list.conf global-list.conf; do
      curl -fsSL "$src/release-rules/v2fly/$file" -o "smartdns/rules/$file"
      test -s "smartdns/rules/$file"
    done
  fi
  curl -fsSL "$src/main/docs/$mode/docker-compose.yml" -o smartdns.yml.new
  curl -fsSL "$src/main/docs/$mode/smartdns.conf" -o smartdns/smartdns.conf.new
  docker compose -f smartdns.yml.new config -q
  mv smartdns/smartdns.conf.new smartdns/smartdns.conf
  mv smartdns.yml.new smartdns.yml
)
```

模板默认使用 `pymumu/smartdns:latest`。如需与仓库的 [自动化测试](../tests/smartdns.sh) 使用相同版本，可在 `/opt/smartdns.yml` 中将 `image` 改为 `pymumu/smartdns:Release48.5`。

如需 AI 和流媒体分流，按上文下载文件并编辑宿主机的 `/opt/smartdns/smartdns.conf`。两个客户端模板已有 `cn_dns` 和 `gb_dns` 组，可以直接引用。

**代理地址**　使用 `client-proxy` 时，修改配置末尾的 `proxy-server` 行，保留名称 `socks5`。例如代理运行在路由器的 `192.168.1.1:7890`，且允许来自容器的连接，可写成以下形式。

```conf
proxy-server socks5://192.168.1.1:7890 -name socks5
```

容器里的 `127.0.0.1` 指向容器自身。模板中只有带 `-proxy socks5` 的上游经过代理。上游主机名的引导解析和默认查询仍需能直连对应服务器。

**监听端口**　模板将容器的 UDP 53 映射到宿主机 `127.0.0.1:53`。若 dnsmasq 已使用 53，或要同时支持 TCP，可把 `/opt/smartdns.yml` 中的 `ports` 段改为以下内容。下文验证时相应改用端口 6053。

```yaml
    ports:
      - "127.0.0.1:6053:53/udp"
      - "127.0.0.1:6053:53/tcp"
```

### 启动服务

```sh
docker compose -f /opt/smartdns.yml up -d smartdns
docker compose -f /opt/smartdns.yml ps
docker compose -f /opt/smartdns.yml logs --tail 30 smartdns
```

## 验证分流

先直接查询 SmartDNS，再调整系统或路由器的 DNS。以下命令使用 `dig`，Debian 可安装 `dnsutils`。使用备用端口时将第一行改为 `port=6053`。

```sh
port=53
for domain in www.baidu.com github.com chatgpt.com api.openai.com www.netflix.com; do
  echo "$domain"
  dig @127.0.0.1 -p "$port" "$domain" A +short
done
```

返回 IP 说明查询有应答。要确认命中的 DNS 组，查看审计日志中的 `group` 字段。仓库的 Docker 模板已开启审计，可在宿主机执行以下命令。

```sh
tail -n 30 /opt/smartdns/audit/smartdns-audit.log
```

使用 `client` 或 `client-proxy` 模板，并添加上文两组专用规则后，预期结果如下。

| 查询 | 预期分组 | 检查内容 |
| :--- | :--- | :--- |
| `www.baidu.com` | `cn_dns` | 国内规则 |
| `github.com` | `gb_dns` | 国外规则 |
| `chatgpt.com` | `ai_dns` | 同时出现在国外和 AI 列表时，AI 规则生效 |
| `api.openai.com` | `ai_dns` | `openai.com` 覆盖子域名 |
| `www.netflix.com` | `media_dns` | 流媒体规则 |

原生安装可在主配置中启用 `audit-enable yes`，并通过 `audit-file` 指定可写的日志路径。审计记录包含查询域名，排查结束后可按需关闭。

## 接入设备和应用

- **Linux / VPS**　SmartDNS 监听本机 53 端口时，在当前网络管理工具中将 DNS 设为 `127.0.0.1`。使用 systemd-resolved 的主机可用 `resolvectl status` 确认实际生效的服务器。记录原值，方便回退。
- **OpenWrt**　让 dnsmasq 继续监听 53，将 SmartDNS 的宿主机端口设为 6053。在 LuCI 的「网络 → DHCP/DNS → DNS 转发」填写 `127.0.0.1#6053`。若全部请求都要走 SmartDNS，同时检查其他转发地址和从 WAN 获取的 DNS。SmartDNS 的上游应避开本机 dnsmasq，防止循环转发。
- **OpenClash、sing-box、Xray 等**　同机运行的程序可把上游 DNS 设为 SmartDNS 的监听地址和端口。例如 OpenClash 在自定义 DNS 的 NameServer 列表中添加 `127.0.0.1:6053`。若两个服务分别运行在容器里，可将它们加入同一 Docker 网络，通过服务名 `smartdns:53` 访问。

接入后从实际使用的设备或应用发起一次查询，在 SmartDNS 审计日志中确认能看到该域名。

## 更新与回退

仓库的定时构建设在每天北京时间 06:00。设备读取本地文件，需要重新下载并重启服务才能使用新规则。旧订阅链接中的 `/main/` 改为 `/release-rules/`，配置模板仍从 `main/docs/` 获取。

1. 备份当前 `smartdns.conf` 和 `rules/` 目录。Docker 示例可执行 `cp -a /opt/smartdns /opt/smartdns-backup-$(date +%Y%m%d-%H%M%S)`。
2. 重新执行[下载规则](#下载规则)中的命令。更新汇总文件时，按实际使用的列表修改 `for file in` 后面的文件名，例如 `china-list.conf global-list.conf ai-list.conf media-list.conf`。单项文件需从索引中的对应子目录下载，保存到 `domain-set` 指向的位置。下载成功后再重启。
3. 重复[验证分流](#验证分流)中的查询。需要回退时，恢复备份中的配置和规则并再次重启。停用 SmartDNS 前，先将系统或路由器的 DNS 恢复到原来的设置。

| Docker 操作 | 命令 |
| :--- | :--- |
| 修改规则或主配置后重启 | `docker compose -f /opt/smartdns.yml restart smartdns` |
| 修改端口映射后重新创建 | `docker compose -f /opt/smartdns.yml up -d smartdns` |
| 更新镜像 | `docker compose -f /opt/smartdns.yml pull smartdns`，随后执行上面的 `up -d` |
| 停止服务 | `docker compose -f /opt/smartdns.yml stop smartdns` |

## 常见问题

| 现象 | 优先检查 |
| :--- | :--- |
| 启动时提示端口已占用 | 用 `ss -lntup` 查看 53 端口，按需修改宿主机端口和客户端转发地址。 |
| 日志提示规则文件不可读 | 核对文件名、读权限和容器内路径。Docker 可用 `docker exec smartdns ls -l /etc/smartdns/rules` 查看。 |
| 有些域名走了其他组 | 在规则文件中查找该域名及其父域名，再检查加载顺序、精确匹配和更具体的子域名规则。 |
| 普通查询正常，国外域名超时 | 检查客户端模板使用的 TCP 853 是否可达。代理模板还需检查代理地址、端口、认证和引导解析。 |
| 手动查询正常，应用查询没有日志 | 检查应用缓存、自带的加密 DNS 和代理软件的 DNS 接管设置。 |
