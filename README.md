# SmartDNS_Rule

为 SmartDNS 提供按来源、服务分类的域名列表。GitHub Actions 每天北京时间 06:00 定时构建，验证通过后更新 `release-rules` 分支。

## 下载地址

[完整下载索引](https://github.com/jklolixxs/SmartDNS_Rule/tree/release-rules) · [AI 分项](https://github.com/jklolixxs/SmartDNS_Rule/tree/release-rules#ai) · [流媒体分项](https://github.com/jklolixxs/SmartDNS_Rule/tree/release-rules#流媒体)

| 规则 | blackmatrix7 | Loyalsoldier | v2fly |
| :--- | :---: | :---: | :---: |
| AI 汇总 | [下载](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/blackmatrix7/ai-list.conf) | [下载](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/Loyalsoldier/ai-list.conf) | [下载](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly/ai-list.conf) |
| 流媒体汇总 | [下载](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/blackmatrix7/media-list.conf) | [下载](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/Loyalsoldier/media-list.conf) | [下载](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly/media-list.conf) |
| 国内域名 | [下载](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/blackmatrix7/china-list.conf) | [下载](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/Loyalsoldier/china-list.conf) | [下载](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly/china-list.conf) |
| 国外域名 | [下载](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/blackmatrix7/global-list.conf) | [下载](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/Loyalsoldier/global-list.conf) | [下载](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly/global-list.conf) |

按行选择用途，按列选择来源。只需要某个平台时，可直接下载 [OpenAI / ChatGPT](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly/ai/openai-list.conf)、[Claude](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly/ai/claude-list.conf)、[Gemini](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly/ai/gemini-list.conf)、[Netflix](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly/media/netflix-list.conf)、[Disney+](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly/media/disney-list.conf) 或 [YouTube](https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly/media/youtube-list.conf) 等单项文件。完整索引列出了各来源的可用分项和规则条数。

**旧链接迁移**　原有三个来源的下载地址中，将 `/main/` 改为 `/release-rules/`，jsDelivr 地址将 `@main/` 改为 `@release-rules/`。Netflix 和 Disney+ 文件位于各来源的 `media/` 目录。原 1Stream 清单用户可按需改用上表的流媒体汇总。

## 快速使用

以 v2fly 为例，把两个汇总文件下载到 SmartDNS 可读取的目录。

```sh
mkdir -p /etc/smartdns/rules
base=https://raw.githubusercontent.com/jklolixxs/SmartDNS_Rule/release-rules/v2fly
curl -fsSL "$base/ai-list.conf" -o /etc/smartdns/rules/ai-list.conf
curl -fsSL "$base/media-list.conf" -o /etc/smartdns/rules/media-list.conf
```

在 `smartdns.conf` 中引用列表，把 `ai_dns` 和 `media_dns` 换成已配置的上游 DNS 组名。已有国内、国外分流时，将以下配置放在通用规则之后。

```conf
domain-set -name ai -type list -file /etc/smartdns/rules/ai-list.conf
nameserver /domain-set:ai/ai_dns

domain-set -name media -type list -file /etc/smartdns/rules/media-list.conf
nameserver /domain-set:media/media_dns
```

更新文件或配置后，重新加载或重启 SmartDNS。使用仓库中的 Docker 示例时，宿主机目录 `/opt/smartdns/rules` 对应容器内的 `/etc/smartdns/rules`。[部署教程](docs/README.md)

## 规则来源

| 来源 | 国内 / 国外 | AI 和流媒体 |
| :--- | :--- | :--- |
| [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script/tree/master/rule/Clash) | ChinaMax / Global | 从各服务的 Clash 列表提取域名，合并同一服务的分类，如 Claude 与 Anthropic |
| [Loyalsoldier/v2ray-rules-dat](https://github.com/Loyalsoldier/v2ray-rules-dat/tree/release) | direct-list / proxy-list | 读取该来源发布的 `geosite.yml` 分类文本 |
| [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community) | geolocation-cn、tld-cn / geolocation-!cn、tld-!cn | 读取该来源发布的 `dlc.dat_plain.yml` 分类文本 |

- 每个来源独立生成。AI 汇总包含所选 AI 服务，Loyalsoldier 和 v2fly 另合入 `category-ai-!cn`。流媒体汇总由所选视频、直播及音乐平台合并而成。平台列表可能包含登录、支付或 CDN 等共享域名。
- 文件采用 SmartDNS `domain-set` 的 `list` 格式。每行一条，`example.com` 匹配域名及其子域名，`-.example.com` 仅匹配该域名。构建时排序、去重，跳过关键词、正则、IP、进程和带 `@ads` 标记的规则，国外及服务分类另跳过 `@cn`。

## 分支与构建

| 分支 | 内容 |
| :--- | :--- |
| [main](https://github.com/jklolixxs/SmartDNS_Rule/tree/main) | [服务分类配置](configs/categories.json)、构建脚本、测试、使用教程与 [GitHub Actions](.github/workflows/build.yml) |
| [release-rules](https://github.com/jklolixxs/SmartDNS_Rule/tree/release-rules) | 最新的 SmartDNS 域名列表和下载索引 |

本地使用 Python 3.13，在仓库根目录执行以下命令。生成文件保存在 `build/release-rules/`。

```sh
python -m pip install PyYAML==6.0.3
python -m unittest discover -s tests -v
python -m scripts.build
```
