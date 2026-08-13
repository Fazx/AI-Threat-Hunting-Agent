# Splunk 数据源字段参考文档

> 生成 SPL 查询时，请严格参考以下字段信息。尽量只使用列出的字段，避免读取 _raw 字段，以节省资源提高性能。

## 1. 服务器网络连接日志

- **Index**: `ali_sas`
- **Sourcetype**: `aegis-log-network`
- **样例查询**: `index=ali_sas sourcetype=aegis-log-network dst_ip="1.2.3.4" | stats count by host_ip, proc_name, dst_ip, dst_port`
- **用途**: 记录服务器的实时网络连接和进程行为审计日志（云安全中心网络与进程监控）

### 字段说明

| 字段分类 | 字段名 | 说明 |
|---------|--------|------|
| 服务器标识 | `instance_id` | 服务器实例ID |
| 服务器标识 | `host_ip` | 服务器IP地址 |
| 服务器标识 | `uuid` | 服务器唯一标识 |
| 服务器标识 | `sas_group_name` | 服务器分组名称 |
| 进程信息 | `pid` | 进程ID |
| 进程信息 | `ppid` | 父进程ID |
| 进程信息 | `proc_name` | 进程名称 |
| 进程信息 | `proc_path` | 进程路径 |
| 进程信息 | `parent_proc_name` | 父进程名称 |
| 进程信息 | `proc_start_time` | 进程启动时间 |
| 进程信息 | `uid` | 进程所属用户ID |
| 进程信息 | `username` | 进程所属用户名 |
| 命令链 | `cmd_chain` | 进程命令链 |
| 命令链 | `cmd_chain_index` | 命令链索引，可关联完整链路 |
| 命令链 | `srv_comm` | 父进程关联的命令名 |
| 容器信息 | `container_hostname` | 容器主机名 |
| 容器信息 | `container_id` | 容器ID |
| 容器信息 | `container_name` | 容器名称 |
| 容器信息 | `container_image_id` | 容器镜像ID |
| 容器信息 | `container_image_name` | 容器镜像名称 |
| 网络连接 | `net_connect_dir` | 连接方向：`in`=入方向，`out`=出方向 |
| 网络连接 | `src_ip` | 源IP地址 |
| 网络连接 | `src_port` | 源端口 |
| 网络连接 | `dst_ip` | 目标IP地址 |
| 网络连接 | `dst_port` | 目标端口 |
| 网络连接 | `connection_type` | 协议类型（tcp等） |
| 网络连接 | `type` | 连接行为：`connect`=主动发起、`accept`=接收连接、`listen`=端口监听 |
| 网络连接 | `status` | 连接状态（5=established已建立等） |
| 时间 | `start_time` | 事件发生时间戳 |

---

## 2. 服务器进程启动日志

- **Index**: `ali_sas`
- **Sourcetype**: `aegis-log-process`
- **样例查询**: `index=ali_sas sourcetype=aegis-log-process proc_name="powershell.exe" | stats count by host_ip, username, cmdline, parent_proc_name`
- **用途**: 记录服务器的进程执行和命令行行为审计日志（云安全中心进程监控）

### 字段说明

| 字段分类 | 字段名 | 说明 |
|---------|--------|------|
| 服务器标识 | `instance_id` | 服务器实例ID |
| 服务器标识 | `host_ip` | 服务器IP地址 |
| 服务器标识 | `uuid` | 服务器唯一标识 |
| 服务器标识 | `sas_group_name` | 服务器分组名称 |
| 进程信息 | `pid` | 进程ID |
| 进程信息 | `ppid` | 父进程ID |
| 进程信息 | `proc_name` | 进程名称 |
| 进程信息 | `proc_path` | 进程路径 |
| 进程信息 | `proc_start_time` | 进程启动时间 |
| 父进程信息 | `parent_proc_name` | 父进程名称 |
| 父进程信息 | `parent_proc_path` | 父进程路径 |
| 父进程信息 | `parent_cmd_line` | 父进程命令行 |
| 父进程信息 | `parent_proc_start_time` | 父进程启动时间 |
| 命令行 | `cmdline` | 进程启动的完整命令行 |
| 命令行 | `cmd_index` | 命令行参数索引 |
| 命令行 | `comm` | 进程关联命令名 |
| 命令行 | `cmd_chain` | 进程命令链 |
| 命令行 | `cmd_chain_index` | 命令链索引 |
| 命令行 | `srv_cmd` | 祖进程命令行 |
| 运行环境 | `cwd` | 进程运行目录 |
| 运行环境 | `tty` | 终端信息 |
| 用户信息 | `uid` | 用户ID |
| 用户信息 | `username` | 用户名 |
| 用户信息 | `gid` | 用户组ID |
| 用户信息 | `groupname` | 用户组名 |
| 容器信息 | `container_hostname` | 容器主机名 |
| 容器信息 | `container_id` | 容器ID |
| 容器信息 | `container_name` | 容器名称 |
| 容器信息 | `container_image_id` | 容器镜像ID |
| 容器信息 | `container_image_name` | 容器镜像名称 |
| 时间 | `start_time` | 事件发生时间戳 |

---

## 3. 服务器DNS请求日志

- **Index**: `ali_sas`
- **Sourcetype**: `aegis-log-dns-query`
- **样例查询**: `index=ali_sas sourcetype=aegis-log-dns-query domain="*.evil.com" | stats count by host_ip, domain, proc_path, cmdline`
- **用途**: 记录服务器的DNS请求审计日志（云安全中心DNS行为监控）

### 字段说明

| 字段分类 | 字段名 | 说明 |
|---------|--------|------|
| 服务器标识 | `instance_id` | 服务器实例ID |
| 服务器标识 | `host_ip` | 服务器IP地址 |
| 服务器标识 | `uuid` | 服务器唯一标识 |
| 服务器标识 | `sas_group_name` | 服务器分组名称 |
| DNS信息 | `domain` | DNS请求的目标域名 |
| 进程信息 | `pid` | 发起DNS请求的进程ID |
| 进程信息 | `ppid` | 父进程ID |
| 进程信息 | `cmdline` | 发起请求的完整命令行 |
| 进程信息 | `proc_path` | 进程路径 |
| 进程信息 | `cmd_chain` | 进程命令链 |
| 时间 | `time` | DNS请求捕获时间 |
| 时间 | `start_time` | 事件发生时间戳 |
