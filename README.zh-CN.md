# HomeLab Network Doctor（家庭网络医生）

[English](README.md)

一个零依赖的 Python 小工具，专门回答家庭实验室玩家凌晨一点最常问的问题：
**“网断了——到底是哪一层坏的？”**

一份报告同时检查：

- **指定 DNS 服务器的真实回答**：直接问你的路由器、AdGuard Home 或运营商
  DNS，而不是操作系统随便用的那个。DNS 客户端是手写的，只用标准库。
- **去广告误拦**：正常域名解析成 `0.0.0.0`，说明去广告名单把某个服务需要
  的域名吞了。报告会明确指出，并建议只放行这一个域名，而不是关掉去广告。
- **fake-IP 段不一致**：OpenClash 常用 `198.18.0.0/16`，sing-box 常用
  `198.19.0.0/16`。fake-IP 对发它的那个内核没问题，但第二台软路由、或带
  SSRF 校验的服务会拒绝它。报告会提前标出来，省得你猜一小时。
- **TCP 连通性**：网关、面板、各种服务的端口通不通。
- **HTTP 连通性**：区分“网站回了 403”（网络没问题）和“根本连不上”。

这个工具来自一套真实长期运行的家庭实验室：Proxmox VE、iStoreOS/OpenWrt、
OpenBox（sing-box）、AdGuard Home 和 NAS。大多数“代理坏了”的事故，最后查
出来都是下一层的 DNS、fake-IP 或去广告名单问题。

## 快速开始

只需要 Python 3.10+，不用装任何依赖：

```bash
git clone https://github.com/RaisonShen/homelab-network-doctor.git
cd homelab-network-doctor
PYTHONPATH=src python3 -m homelab_network_doctor \
  --dns 192.168.1.1 --host example.com --blocked-host doubleclick.net
```

有检查失败时退出码为 `1`，可以直接放进 cron、systemd 定时器或监控脚本。

## 配置文件

```bash
homelab-network-doctor example-config > config.json
# 改 config.json：填你的 DNS、域名、服务
homelab-network-doctor --config config.json --format markdown --output report.md
```

示例见 [`examples/config.example.json`](examples/config.example.json)，
报告格式支持 `text`、`markdown`、`json`。

## 完整闭环（v0.2）

```bash
# 装服务前：你的去广告 DNS 会不会把它的域名吞了
homelab-network-doctor preflight --dns 192.168.1.1 --domain api.example.com

# 两条网关链路各自自洽吗
homelab-network-doctor chains --config config.json

# 面板部署把去广告规则洗了：守护自愈（先 dry-run 看）
homelab-network-doctor guardian --config-file /opt/open-box/etc/config.json \
  --rule-set adblock=/opt/open-box/etc/adblock.srs --dry-run

# 只知道症状时：证据 → 可能原因 → 建议
homelab-network-doctor diagnose one-chain --config config.json

# 每日巡检，只报变化
homelab-network-doctor --config config.json --history history.jsonl
```

## 文档

- [从零到闭环](docs/from-zero-to-closed-loop.zh-CN.md)：这套家庭网络怎么
  搭起来、折腾过哪些问题、怎么解决、后期怎么长期维护
- [故障日志](docs/incidents.md)：11 个真实故障，症状/证据/根因/修复/防再发
- [维护手册](docs/maintenance.md)：日/周/月节奏，cron 与 systemd 示例
- [架构](docs/architecture.md) 与 [故障排查手册](docs/troubleshooting.md)

## 开发

```bash
python3 -m unittest discover -s tests -v
```

只用标准库，没有依赖要审计，路由器、NAS、任何有 Python 3.10+ 的机器都能跑。

## 许可证

MIT
