# M4 · DeepSeek 对话、记忆与设置 报告

> 版本：2026-12-12
> 范围：M4 全部内容（DeepSeek 接入、人格卡、状态注入、记忆、主动搭话、离线降级、安全保险丝、设置与记忆管理）
> 未包含：TTS（按你的要求暂时不做）、CG 开放给模型（避免剧透/误触）

![M4 聊天面板](images/M4_chat.png)

![M4 设置里的 Key / 启用 / 备用模型](images/M4_settings.png)

![M4 记忆管理](images/M4_memory.png)

## 1. 这一版做了什么

M4 把「桌面上的她」从“播官方台词”变成“会听、会记、会主动”：

- **设置里填 API Key**：密码框输入 → 保存后 Key 用 Electron `safeStorage`（Windows DPAPI）加密存本机；保存后「启用 AI 对话」才会亮起。可随时清除 Key、测试连接。
- **双模型**：默认 `deepseek-flash`；打开「备用模型」后，主模型超时/429/5xx 会自动切 `deepseek-v4-pro`。
- **人格卡**：从官方 1444 条台词与 `research/lore/角色考据.md §11` 提炼的固定 system prompt，包含身份、口癖、三档醉态、动作表、记忆规则、安全保险丝。
- **状态注入**：每次请求带上真实时间/时段、醉意值与 A/B/C 档位、陪伴天数、场景（待机/聊天/音乐/收藏/对决）、最近 4 个动作、音乐、对决状态。
- **JSON 输出**：`say / emotion / action / voice_intent / serve / memory_write`；非法 action/voice 自动回落，不会卡死。
- **动作/语音**：动作只从本地 inplace 白名单挑（干杯/喝/鞠躬/凑近/洗牌）；自由台词默认**文字 + 静音口型**，按情绪偶尔叠一条官方短语音（如「真拿你没办法」「要喝了哦」），不做声线克隆，也不是 TTS。
- **长期记忆**：`profile / preference / expression / habit / relationship` 五类；最多 120 条、去重、敏感内容过滤。设置里「记忆」可以逐条删除、清空长期记忆、清空对话历史。
- **短期历史**：最近 12 轮（24 条消息）随记忆一起加密落盘，重启后她仍能接上上次的话题。
- **主动搭话**：在原有「自主说话」频率上，AI 开启时优先走一次便宜的主动短对话；每小时最多 3 次、间隔至少 8 分钟，失败则回落到官方台词。
- **离线降级**：没 Key / 没网 / 超时 / JSON 坏了 / 当天次数用完 → 本地规则 + 官方语音库继续陪聊，不弹错误框。
- **安全保险丝**：真实自伤/轻生表达 → 立刻停病娇表演、不给伤害方法、建议 12356 / 110 / 120；「别演了/严肃点」→ 立即出戏。安全路径不写入记忆、不消耗 AI 次数。

## 2. 使用方式

1. 右键角色 → **和她说…**（托盘菜单也有「和她说…」）。
2. 第一次先右键 → 大小 / 设置 → 在「DeepSeek 对话」里粘贴 Key → **保存** → 点「启用 AI 对话」。
3. 输入框里打字，Enter 发送；她的回复同时出现在聊天记录和气泡里，会配合动作/官方短语音/静音口型。
4. 「记忆」按钮查看她记住的你；「清除 Key」会关闭 AI，变回纯官方台词模式。

## 3. 请求与成本

- 端点：`https://api.deepseek.com/chat/completions`
- 参数：`model=deepseek-flash`（或 `deepseek-v4-pro`）、`thinking={type:"disabled"}`、`response_format={type:"json_object"}`、`temperature≈1.12`、`max_tokens 260–340`
- 超时：单次 9s；429/5xx 重试一次（550ms），主模型失败且备用开启时切 v4-pro
- 上下文：固定人格卡放最前（吃 KV cache），后面才追加状态/记忆/最近历史；历史只保留 12 轮
- 每日上限：默认 60 次（`aiDailyLimit`，可在 config 调），设置里显示今日用量
- 估算：按 DeepSeek 官方 2026-12 价，50 轮/天、关思考 + JSON 约 **0.04–0.08 元/天**（1–2.5 元/月）；开思考约翻倍。实际以官方账单为准。

## 4. 文件改动

| 文件 | 作用 |
|---|---|
| `app/ai.js` | 主进程：Key 加密读写、DeepSeek 请求/重试/模型兜底、JSON 校验、记忆与历史、每日限额、IPC 数据 |
| `app/ai_persona.js` | 固定人格卡 / 主动搭话提示 / 严肃模式提示（稳定前缀） |
| `app/main.js` | `ai*` 配置默认值、Key/记忆/AI IPC、托盘「和她说…」、AI 测试 shot 变体 |
| `app/preload.js` | 暴露 `aiStatus / aiSetKey / aiClearKey / aiTest / aiChat / aiMemory*`，不暴露明文 Key |
| `app/renderer/index.html` | `#aiChat` 聊天面板、`#aiMem` 记忆管理 |
| `app/renderer/style.css` | 聊天面板/记忆面板/设置 AI 区样式，设置面板可滚动、半透明改不透明 |
| `app/renderer/app.js` | 聊天面板、设置 AI 区、人格调用、动作/语音映射、记忆管理、主动搭话、离线规则、安全保险丝、调试卷口 |
| `tools/ai/mock_deepseek.js` | 无 Key 开发/自动化用的本地 mock（支持主模型 500、坏 JSON、记忆写入等场景） |
| `tools/packaging/refresh_release.py` | 刷新 release 时同时拷贝 `ai.js / ai_persona.js` |

## 5. 安全与隐私

- Key 只存在主进程 `safeStorage` 加密文件 `ai_key.bin`；`config.json` 里没有 Key；渲染进程保存后不再拿到明文。
- 记忆与历史写 `ai_memory.bin`，同样优先 safeStorage 加密；随 Windows 用户 DPAPI 绑定。
- 日志只记录错误码/模型/延迟，不记录 Key、对话正文；`redact()` 兜底。
- 模型不获得任何文件/工具/系统能力；只能选本地白名单动作和语音意图。
- 记忆写入前过滤密码、身份证、银行卡、住址、病史、自伤细节等敏感内容。
- 安全路径（自伤/轻生/要求出戏）不走 API、不写入记忆、不消耗次数。

## 6. 验证记录（本机 mock，无真实 Key）

复现方式：

```bash
# 1) 起本地 mock
node tools/ai/mock_deepseek.js
# 2) 用隔离 userData 启动（会注入测试 Key，不会碰正式配置）
FEMME_USERDATA=.../research/_scratch/ai_userdata \
FSD_AI_BASE_URL=http://127.0.0.1:18765 \
FSD_AI_TEST_KEY=sk-test-1234567890abcdef \
app/node_modules/electron/dist/electron.exe app --no-sandbox --shot=aitest
```

| 场景 | 结果 |
|---|---|
| 空 Key 打开设置 | 显示「未填写」，启用按钮禁用，聊天落到本地并播放官方语音「嘻嘻。欢迎回来。」 |
| UI 填 Key → 保存 → 启用 | Key 加密保存，`sk-****mnop`；启用后聊天返回 AI JSON；输入框清空 |
| 重启后 Key 仍在 | 不依赖环境变量启动，`hasKey=true`，聊天正常 |
| 两轮 AI 对话 + 记忆 | 第 1 轮欢迎，第 2 轮咖啡；长期记忆 1 条「达令喜欢喝咖啡」 |
| 习惯/表达记忆 | 「凌晨三点睡」→ 生活习惯；「叫我达令」→ 说话方式；记忆面板分栏显示 |
| 主模型 500 | 自动切 `deepseek-v4-pro`，`fallbackUsed=true`，延迟约 1.05s |
| 断网 / 非法端口 | 自动回落本地官方语音，不弹错 |
| 安全保险丝 | 「我不想活了」→ 本地危机回应，未发 API；「别演了」→ 出戏回应 |
| 主动搭话 | 调用成功，气泡出现「干杯。今晚这一杯……」；每小时限 3 次 |
| 记忆删除/清空 | 删除单条、清空历史、清空长期记忆均生效，状态同步 |
| 清除 Key | Key 状态变「未填写」，AI 关闭，启用按钮禁用 |
| 每日次数用完 | 返回 `daily_limit`，转本地官方语音，提示「今天的 AI 次数用完了」 |
| 输入焦点 | 点击输入框 → `activeElement=aiInput`，输入「你好，达令」→ Enter 发送成功 |
| 小尺寸 260px | 聊天面板可点击（`inter` 命中 true）、输入正常、不撑破窗口 |
| 打包版 release | Key 保存/启用/聊天/记忆面板均通过，`ai.js` 随包加载 |

## 7. 已知限制 / 下一步

- **TTS 未接**：按你的要求暂时不做；AI 自由台词没有完整配音，使用静音口型 + 偶尔官方短语音反应。以后可接通用日语女声（不克隆官方声线）。
- **CG 不开放给模型**：M4 的 JSON 没有 `cg` 字段，避免 AI 随机剧透或误触 M3 收藏；后续可以加“只允许已解锁的特殊 CG”白名单。
- **语音匹配是“反应音”**：不是逐字对应 AI 文本；她说的中文在气泡里，日语短反应音只是情绪垫音。
- **聊天记录不跨重启展示**：长期记忆/短期历史会持久化并继续喂给模型，但聊天窗口本身是空的（避免一次显示太多旧内容）。
- **safeStorage 同步 API 在 Electron 45 有 deprecated 警告**：当前 Windows 正常工作，后续可迁移 `encryptStringAsync`。
- **真实 Key 尚未实测**：所有网络路径用本地 mock 验证；你填入真实 Key 后建议先点「测试连接」。
- **模型名固定为设计文档的 `deepseek-flash` / `deepseek-v4-pro`**：已核对 2026-12 DeepSeek 官方文档，均为当前有效模型名。

## 8. 验收对照

- [x] Key 可在设置里填入、保存、启用/关闭、清除
- [x] 保存的 Key 重启后仍可用
- [x] `deepseek-flash`，`thinking` 关闭，JSON 输出
- [x] `deepseek-v4-pro` 备用模型可开关
- [x] 人格卡 + 状态注入 + 短期历史 + 长期记忆
- [x] 动作/语音白名单与非法值回落
- [x] 主动搭话 + 频率限制
- [x] 离线官方语料降级
- [x] 安全保险丝优先于角色扮演
- [x] 记忆查看/删除/清空
- [x] 小尺寸与现有 M1–M3 功能回归
